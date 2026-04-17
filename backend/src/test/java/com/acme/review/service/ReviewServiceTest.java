package com.acme.review.service;

import com.acme.review.config.PythonClientProperties;
import com.acme.review.dto.HandoffDecision;
import com.acme.review.dto.HandoffRequest;
import com.acme.review.dto.ReviewAsyncResponse;
import com.acme.review.dto.ReviewCallbackRequest;
import com.acme.review.dto.ReviewMode;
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
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.cloud.stream.function.StreamBridge;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.web.reactive.function.client.ClientResponse;
import org.springframework.web.reactive.function.client.ExchangeFunction;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.atLeast;
import static org.mockito.Mockito.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class ReviewServiceTest {

    private ReviewService reviewService;
    private StubExchangeFunction exchangeFunction;
    private ReviewTaskRepository reviewTaskRepository;
    private ReviewResultRepository reviewResultRepository;
    private StreamBridge streamBridge;

    @BeforeEach
    void setUp() {
        exchangeFunction = new StubExchangeFunction();
        WebClient client = WebClient.builder().baseUrl("http://localhost:8000").exchangeFunction(exchangeFunction).build();

        PythonClientProperties properties = new PythonClientProperties();
        properties.setBaseUrl("http://localhost:8000");
        properties.setSyncPath("/ai/review/sync");
        properties.setTimeoutMs(1000);

        reviewTaskRepository = mock(ReviewTaskRepository.class);
        reviewResultRepository = mock(ReviewResultRepository.class);
        streamBridge = mock(StreamBridge.class);
        when(reviewTaskRepository.save(any(ReviewTask.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(reviewResultRepository.save(any(ReviewResult.class))).thenAnswer(invocation -> invocation.getArgument(0));

        reviewService = new ReviewService(client, properties, reviewTaskRepository, reviewResultRepository, streamBridge);
    }

    @Test
    void shouldPersistTaskAndResultWhenPythonSucceeds() {
        exchangeFunction.setResponse(ClientResponse.create(HttpStatus.OK)
                .header("Content-Type", MediaType.APPLICATION_JSON_VALUE)
                .body("{" +
                        "\"taskId\":\"python-task\"," +
                        "\"riskScore\":0.9," +
                        "\"riskSummary\":\"summary\"," +
                        "\"needHumanReview\":false," +
                        "\"details\":[\"d1\"]" +
                        "}")
                .build());

        ReviewSyncResponse actual = reviewService.runSyncReview(sampleRequest(ReviewMode.SYNC));

        assertThat(actual.getTaskId()).isNotBlank();
        assertThat(actual.getRiskScore()).isEqualTo(0.9);

        ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
        verify(reviewTaskRepository, org.mockito.Mockito.atLeast(3)).save(taskCaptor.capture());
        List<ReviewTaskStatus> statuses = taskCaptor.getAllValues().stream().map(ReviewTask::getStatus).toList();
        assertThat(statuses).isNotEmpty();
        assertThat(statuses.get(statuses.size() - 1)).isEqualTo(ReviewTaskStatus.SUCCESS);

        ArgumentCaptor<ReviewResult> resultCaptor = ArgumentCaptor.forClass(ReviewResult.class);
        verify(reviewResultRepository).save(resultCaptor.capture());
        assertThat(resultCaptor.getValue().getRiskScore()).isEqualTo(0.9);
    }

    @Test
    void shouldMarkTaskFailedWhenPythonReturnsError() {
        exchangeFunction.setResponse(ClientResponse.create(HttpStatus.INTERNAL_SERVER_ERROR)
                .body("boom")
                .build());

        assertThatThrownBy(() -> reviewService.runSyncReview(sampleRequest(ReviewMode.SYNC)))
                .isInstanceOf(PythonServiceException.class)
                .hasMessageContaining("Python service responded with status");

        ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
        verify(reviewTaskRepository, org.mockito.Mockito.atLeast(3)).save(taskCaptor.capture());
        List<ReviewTaskStatus> statuses = taskCaptor.getAllValues().stream().map(ReviewTask::getStatus).toList();
        assertThat(statuses).contains(ReviewTaskStatus.FAILED);

        ArgumentCaptor<ReviewResult> resultCaptor = ArgumentCaptor.forClass(ReviewResult.class);
        verify(reviewResultRepository).save(resultCaptor.capture());
        assertThat(resultCaptor.getValue().getErrorCode()).isEqualTo("PYTHON_SERVICE_ERROR");
    }

    @Test
    void shouldQueueTaskWhenPublishSucceeds() {
        when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class))).thenReturn(true);

        ReviewAsyncResponse response = reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC));

        assertThat(response.getTaskId()).isNotBlank();
        assertThat(response.getStatus()).isEqualTo("QUEUED");

        ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
        verify(reviewTaskRepository).save(taskCaptor.capture());
        assertThat(taskCaptor.getValue().getStatus()).isEqualTo(ReviewTaskStatus.PENDING);
        verify(streamBridge).send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class));
    }

    @Test
    void shouldMarkFailedAndThrowWhenPublishReturnsFalse() {
        when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class))).thenReturn(false);

        assertThatThrownBy(() -> reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC)))
                .isInstanceOf(AsyncDispatchException.class)
                .hasMessageContaining("taskId=");

        ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
        verify(reviewTaskRepository, atLeast(2)).save(taskCaptor.capture());
        assertThat(taskCaptor.getAllValues().get(taskCaptor.getAllValues().size() - 1).getStatus())
                .isEqualTo(ReviewTaskStatus.FAILED);

        ArgumentCaptor<ReviewResult> resultCaptor = ArgumentCaptor.forClass(ReviewResult.class);
        verify(reviewResultRepository).save(resultCaptor.capture());
        assertThat(resultCaptor.getValue().getErrorCode()).isEqualTo("MQ_PUBLISH_FAILED");
    }

    @Test
    void shouldMarkFailedAndThrowWhenPublishThrows() {
        when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class)))
                .thenThrow(new RuntimeException("rabbit down"));

        assertThatThrownBy(() -> reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC)))
                .isInstanceOf(AsyncDispatchException.class)
                .hasMessageContaining("rabbit down");

        ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
        verify(reviewTaskRepository, atLeast(2)).save(taskCaptor.capture());
        assertThat(taskCaptor.getAllValues().get(taskCaptor.getAllValues().size() - 1).getStatus())
                .isEqualTo(ReviewTaskStatus.FAILED);
    }

    @Test
    void shouldHandleCallbackSuccessAsHumanReview() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-1");
        task.setStatus(ReviewTaskStatus.PROCESSING);

        when(reviewTaskRepository.findByTaskId("task-1")).thenReturn(Optional.of(task));
        when(reviewResultRepository.findByTask_TaskId("task-1")).thenReturn(Optional.empty());

        ReviewCallbackRequest callback = new ReviewCallbackRequest();
        callback.setTaskId("task-1");
        callback.setSuccess(true);
        callback.setNeedHumanReview(true);
        callback.setRiskScore(0.7);
        callback.setRiskSummary("summary");
        callback.setDetails(List.of("d1", "d2"));

        Optional<TaskDetailResponse> result = reviewService.handleCallback(callback);

        assertThat(result).isPresent();
        assertThat(task.getStatus()).isEqualTo(ReviewTaskStatus.HUMAN_REVIEW);
    }

    @Test
    void shouldHandleCallbackFailure() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-2");
        task.setStatus(ReviewTaskStatus.PROCESSING);

        ReviewResult existing = new ReviewResult();
        existing.setTask(task);

        when(reviewTaskRepository.findByTaskId("task-2")).thenReturn(Optional.of(task));
        when(reviewResultRepository.findByTask_TaskId("task-2")).thenReturn(Optional.of(existing));

        ReviewCallbackRequest callback = new ReviewCallbackRequest();
        callback.setTaskId("task-2");
        callback.setSuccess(false);
        callback.setErrorCode("ERR");
        callback.setErrorMessage("boom");

        Optional<TaskDetailResponse> result = reviewService.handleCallback(callback);

        assertThat(result).isPresent();
        assertThat(task.getStatus()).isEqualTo(ReviewTaskStatus.FAILED);
        assertThat(existing.getErrorCode()).isEqualTo("ERR");
    }

    @Test
    void shouldSubmitHandoffApproved() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-3");
        task.setStatus(ReviewTaskStatus.HUMAN_REVIEW);

        when(reviewTaskRepository.findByTaskId("task-3")).thenReturn(Optional.of(task));
        when(reviewResultRepository.findByTask_TaskId("task-3")).thenReturn(Optional.empty());

        HandoffRequest request = new HandoffRequest();
        request.setDecision(HandoffDecision.APPROVED);
        request.setOperator("alice");
        request.setComment("ok");

        Optional<TaskDetailResponse> result = reviewService.submitHandoff("task-3", request);

        assertThat(result).isPresent();
        assertThat(task.getStatus()).isEqualTo(ReviewTaskStatus.SUCCESS);
        assertThat(task.getHandoffDecision()).isEqualTo("APPROVED");
    }

    @Test
    void shouldRejectHandoffWhenTaskNotHumanReview() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-4");
        task.setStatus(ReviewTaskStatus.SUCCESS);

        when(reviewTaskRepository.findByTaskId("task-4")).thenReturn(Optional.of(task));

        HandoffRequest request = new HandoffRequest();
        request.setDecision(HandoffDecision.REJECTED);
        request.setOperator("bob");

        assertThatThrownBy(() -> reviewService.submitHandoff("task-4", request))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("not awaiting human review");
    }

    private ReviewSyncRequest sampleRequest(ReviewMode mode) {
        ReviewSyncRequest request = new ReviewSyncRequest();
        request.setProjectId("proj-1");
        request.setProjectName("name");
        request.setPrUrl("http://example.com/pr/1");
        request.setDiffContent("diff");
        request.setMode(mode);
        return request;
    }

    private static class StubExchangeFunction implements ExchangeFunction {
        private ClientResponse response;

        public void setResponse(ClientResponse response) {
            this.response = response;
        }

        @Override
        public Mono<ClientResponse> exchange(org.springframework.web.reactive.function.client.ClientRequest clientRequest) {
            return Mono.just(response);
        }
    }
}
