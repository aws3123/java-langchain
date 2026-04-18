package com.acme.review.controller;

import com.acme.review.config.ApiAuthenticationEntryPoint;
import com.acme.review.config.ApiKeyAuthenticationFilter;
import com.acme.review.config.SecurityConfig;
import com.acme.review.config.SecurityProperties;
import com.acme.review.dto.ReviewAsyncResponse;
import com.acme.review.dto.ReviewMode;
import com.acme.review.dto.ReviewSyncRequest;
import com.acme.review.dto.ReviewSyncResponse;
import com.acme.review.exception.AsyncDispatchException;
import com.acme.review.service.ReviewService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;

import static org.hamcrest.Matchers.containsString;
import static org.mockito.ArgumentMatchers.any;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = ReviewController.class)
@AutoConfigureMockMvc
@Import({SecurityConfig.class, ReviewControllerTest.SecurityTestConfig.class})
class ReviewControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private ReviewService reviewService;

    private ReviewSyncRequest request;

    @BeforeEach
    void setUp() {
        request = new ReviewSyncRequest();
        request.setProjectId("proj-1");
        request.setProjectName("Demo");
        request.setPrUrl("https://example.com/pr/1");
        request.setDiffContent("diff");
        request.setMode(ReviewMode.SYNC);
    }

    @Test
    void shouldReturnOkWhenServiceSucceeds() throws Exception {
        Mockito.when(reviewService.runSyncReview(any())).thenReturn(
                new ReviewSyncResponse("task-1", 0.8, "ok", false, List.of("detail"))
        );

        mockMvc.perform(post("/api/review/sync")
                        .header("X-API-Key", "test-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request))
                )
                .andExpect(status().isOk());
    }

    @Test
    void shouldReturnAcceptedWhenAsyncSucceeds() throws Exception {
        request.setMode(ReviewMode.ASYNC);
        Mockito.when(reviewService.runAsyncReview(any())).thenReturn(new ReviewAsyncResponse("task-2", "QUEUED"));

        mockMvc.perform(post("/api/review/async")
                        .header("X-API-Key", "test-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request))
                )
                .andExpect(status().isAccepted());
    }

    @Test
    void shouldReturnServiceUnavailableWhenAsyncDispatchFails() throws Exception {
        request.setMode(ReviewMode.ASYNC);
        Mockito.when(reviewService.runAsyncReview(any()))
                .thenThrow(new AsyncDispatchException("task-err-1", "Failed to publish, taskId=task-err-1"));

        mockMvc.perform(post("/api/review/async")
                        .header("X-API-Key", "test-key")
                        .header("X-Trace-Id", "trace-test-1")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.error").value("MessageQueueUnavailable"))
                .andExpect(jsonPath("$.message").value(containsString("taskId=task-err-1")))
                .andExpect(jsonPath("$.traceId").value("trace-test-1"));
    }

    @Test
    void shouldReturnUnauthorizedWhenHeaderMissing() throws Exception {
        mockMvc.perform(post("/api/review/sync")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request))
                )
                .andExpect(status().isUnauthorized());
    }

    @Test
    void shouldReturnBadRequestWhenModeNotSync() throws Exception {
        request.setMode(ReviewMode.ASYNC);
        mockMvc.perform(post("/api/review/sync")
                        .header("X-API-Key", "test-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request))
                )
                .andExpect(status().isBadRequest());
    }

    @Test
    void shouldReturnBadRequestWhenModeNotAsync() throws Exception {
        request.setMode(ReviewMode.SYNC);
        mockMvc.perform(post("/api/review/async")
                        .header("X-API-Key", "test-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request))
                )
                .andExpect(status().isBadRequest());
    }

    @TestConfiguration
    static class SecurityTestConfig {
        @Bean
        SecurityProperties securityProperties() {
            return new SecurityProperties("X-API-Key", "test-key", "callback-token");
        }

        @Bean
        ApiAuthenticationEntryPoint apiAuthenticationEntryPoint() {
            return new ApiAuthenticationEntryPoint();
        }

        @Bean
        ApiKeyAuthenticationFilter apiKeyAuthenticationFilter(SecurityProperties securityProperties) {
            return new ApiKeyAuthenticationFilter(securityProperties);
        }
    }
}
