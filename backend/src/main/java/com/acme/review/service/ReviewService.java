package com.acme.review.service;

import com.acme.review.config.PythonClientProperties;
import com.acme.review.dto.HandoffDecision;
import com.acme.review.dto.HandoffRequest;
import com.acme.review.dto.ReviewAsyncResponse;
import com.acme.review.dto.ReviewCallbackRequest;
import com.acme.review.dto.ReviewSyncRequest;
import com.acme.review.dto.ReviewSyncResponse;
import com.acme.review.dto.ReviewTaskMessage;
import com.acme.review.dto.TaskDetailResponse;
import com.acme.review.entity.ReviewResult;
import com.acme.review.entity.ReviewTask;
import com.acme.review.entity.ReviewTaskStatus;
import com.acme.review.exception.AsyncDispatchException;
import com.acme.review.exception.PythonServiceException;
import com.acme.review.repository.ReviewResultRepository;
import com.acme.review.repository.ReviewTaskRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.cloud.stream.function.StreamBridge;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.ClientResponse;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

@Service
public class ReviewService {

    private static final Logger log = LoggerFactory.getLogger(ReviewService.class);
    private static final String TRACE_ID_KEY = "traceId";
    private static final String ASYNC_OUTPUT_BINDING = "reviewTask-out-0";

    private final WebClient pythonWebClient;
    private final PythonClientProperties pythonClientProperties;
    private final ReviewTaskRepository reviewTaskRepository;
    private final ReviewResultRepository reviewResultRepository;
    private final StreamBridge streamBridge;

    public ReviewService(
            WebClient pythonWebClient,
            PythonClientProperties pythonClientProperties,
            ReviewTaskRepository reviewTaskRepository,
            ReviewResultRepository reviewResultRepository,
            StreamBridge streamBridge
    ) {
        this.pythonWebClient = pythonWebClient;
        this.pythonClientProperties = pythonClientProperties;
        this.reviewTaskRepository = reviewTaskRepository;
        this.reviewResultRepository = reviewResultRepository;
        this.streamBridge = streamBridge;
    }

    public ReviewSyncResponse runSyncReview(ReviewSyncRequest request) {
        ReviewTask task = ReviewTask.fromRequest(UUID.randomUUID().toString(), request);
        reviewTaskRepository.save(task);

        task.setStatus(ReviewTaskStatus.PROCESSING);
        reviewTaskRepository.save(task);

        log.info("Calling Python sync API for project {}", request.getProjectId());
        try {
            ReviewSyncResponse response = callPythonSync(request);
            task.setStatus(ReviewTaskStatus.SUCCESS);
            reviewTaskRepository.save(task);

            response.setTaskId(task.getTaskId());
            ReviewResult result = ReviewResult.fromResponse(task, response);
            reviewResultRepository.save(result);
            return response;
        } catch (Exception ex) {
            task.setStatus(ReviewTaskStatus.FAILED);
            reviewTaskRepository.save(task);

            ReviewResult failedResult = new ReviewResult();
            failedResult.setTask(task);
            failedResult.setErrorCode("PYTHON_SERVICE_ERROR");
            failedResult.setErrorMessage(ex.getMessage());
            reviewResultRepository.save(failedResult);

            log.error("Failed to call Python sync API", ex);
            if (ex instanceof PythonServiceException pythonServiceException) {
                throw pythonServiceException;
            }
            throw new PythonServiceException("Failed to call Python service", ex);
        }
    }

    public ReviewAsyncResponse runAsyncReview(ReviewSyncRequest request) {
        ReviewTask task = ReviewTask.fromRequest(UUID.randomUUID().toString(), request);
        task.setStatus(ReviewTaskStatus.PENDING);
        task.setTraceId(resolveTraceId());
        reviewTaskRepository.save(task);

        ReviewTaskMessage message = new ReviewTaskMessage(
                task.getTaskId(),
                task.getProjectId(),
                task.getProjectName(),
                task.getTraceId(),
                task.getMode()
        );

        try {
            boolean sent = streamBridge.send(ASYNC_OUTPUT_BINDING, message);
            if (!sent) {
                throw buildDispatchException(task, "StreamBridge returned false when sending review task", null);
            }
            return new ReviewAsyncResponse(task.getTaskId(), "QUEUED");
        } catch (AsyncDispatchException ex) {
            throw ex;
        } catch (Exception ex) {
            throw buildDispatchException(task, "Failed to publish review task to MQ", ex);
        }
    }

    public Optional<TaskDetailResponse> handleCallback(ReviewCallbackRequest callbackRequest) {
        String taskId = callbackRequest.getTaskId();
        if (taskId == null || taskId.isBlank()) {
            throw new IllegalArgumentException("taskId is required");
        }

        Optional<ReviewTask> optionalTask = reviewTaskRepository.findByTaskId(taskId);
        if (optionalTask.isEmpty()) {
            return Optional.empty();
        }

        ReviewTask task = optionalTask.get();
        ReviewResult result = reviewResultRepository.findByTask_TaskId(taskId)
                .orElseGet(() -> {
                    ReviewResult newResult = new ReviewResult();
                    newResult.setTask(task);
                    return newResult;
                });

        if (callbackRequest.isSuccess()) {
            result.setRiskScore(callbackRequest.getRiskScore());
            result.setRiskSummary(callbackRequest.getRiskSummary());
            result.setNeedHumanReview(callbackRequest.isNeedHumanReview());
            if (callbackRequest.getDetails() != null) {
                result.setDetails(String.join("\n", callbackRequest.getDetails()));
            }
            result.setErrorCode(null);
            result.setErrorMessage(null);

            if (callbackRequest.isNeedHumanReview()) {
                task.setStatus(ReviewTaskStatus.HUMAN_REVIEW);
            } else {
                task.setStatus(ReviewTaskStatus.SUCCESS);
            }
        } else {
            task.setStatus(ReviewTaskStatus.FAILED);
            result.setErrorCode(callbackRequest.getErrorCode() != null ? callbackRequest.getErrorCode() : "CALLBACK_FAILED");
            result.setErrorMessage(callbackRequest.getErrorMessage());
        }

        reviewTaskRepository.save(task);
        ReviewResult savedResult = reviewResultRepository.save(result);
        return Optional.of(TaskDetailResponse.from(task, savedResult));
    }

    public Optional<TaskDetailResponse> getHandoff(String taskId) {
        return getTaskDetail(taskId);
    }

    public Optional<TaskDetailResponse> submitHandoff(String taskId, HandoffRequest handoffRequest) {
        Optional<ReviewTask> optionalTask = reviewTaskRepository.findByTaskId(taskId);
        if (optionalTask.isEmpty()) {
            return Optional.empty();
        }

        ReviewTask task = optionalTask.get();
        if (task.getStatus() != ReviewTaskStatus.HUMAN_REVIEW) {
            throw new IllegalStateException("Task " + taskId + " is not awaiting human review");
        }
        if (handoffRequest.getDecision() == null) {
            throw new IllegalArgumentException("decision is required");
        }

        task.setHandoffDecision(handoffRequest.getDecision().name());
        task.setHandoffOperator(handoffRequest.getOperator());
        task.setHandoffComment(handoffRequest.getComment());
        task.setHandoffHandledAt(Instant.now());

        if (handoffRequest.getDecision() == HandoffDecision.APPROVED) {
            task.setStatus(ReviewTaskStatus.SUCCESS);
        } else {
            task.setStatus(ReviewTaskStatus.FAILED);
        }

        reviewTaskRepository.save(task);
        ReviewResult result = reviewResultRepository.findByTask_TaskId(taskId).orElse(null);
        return Optional.of(TaskDetailResponse.from(task, result));
    }

    public Optional<TaskDetailResponse> getTaskDetail(String taskId) {
        return reviewTaskRepository.findByTaskId(taskId)
                .map(task -> TaskDetailResponse.from(task, reviewResultRepository.findByTask_TaskId(taskId).orElse(null)));
    }

    private ReviewSyncResponse callPythonSync(ReviewSyncRequest request) {
        return pythonWebClient.post()
                .uri(pythonClientProperties.getSyncPath())
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(status -> status.is4xxClientError() || status.is5xxServerError(), this::handleError)
                .bodyToMono(ReviewSyncResponse.class)
                .block();
    }

    private Mono<? extends Throwable> handleError(ClientResponse response) {
        return response.bodyToMono(String.class)
                .defaultIfEmpty("<empty>")
                .flatMap(body -> Mono.error(new PythonServiceException(
                        "Python service responded with status " + response.statusCode() + ", body=" + body
                )));
    }

    private AsyncDispatchException buildDispatchException(ReviewTask task, String reason, Throwable cause) {
        task.setStatus(ReviewTaskStatus.FAILED);
        reviewTaskRepository.save(task);

        String reasonWithCause = reason;
        if (cause != null && cause.getMessage() != null && !cause.getMessage().isBlank()) {
            reasonWithCause = reason + ": " + cause.getMessage();
        }

        ReviewResult failedResult = new ReviewResult();
        failedResult.setTask(task);
        failedResult.setErrorCode("MQ_PUBLISH_FAILED");
        failedResult.setErrorMessage(reasonWithCause + ", taskId=" + task.getTaskId());
        reviewResultRepository.save(failedResult);

        String message = reasonWithCause + ", taskId=" + task.getTaskId();
        return cause == null
                ? new AsyncDispatchException(task.getTaskId(), message)
                : new AsyncDispatchException(task.getTaskId(), message, cause);
    }

    private String resolveTraceId() {
        String traceId = MDC.get(TRACE_ID_KEY);
        if (traceId == null || traceId.isBlank()) {
            return UUID.randomUUID().toString();
        }
        return traceId;
    }
}
