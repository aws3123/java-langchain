package com.acme.review.controller;

import com.acme.review.config.ApiAuthenticationEntryPoint;
import com.acme.review.config.ApiKeyAuthenticationFilter;
import com.acme.review.config.SecurityConfig;
import com.acme.review.config.SecurityProperties;
import com.acme.review.dto.ReviewCallbackRequest;
import com.acme.review.dto.TaskDetailResponse;
import com.acme.review.service.ReviewService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Optional;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = InternalCallbackController.class)
@AutoConfigureMockMvc
@Import({SecurityConfig.class, InternalCallbackControllerTest.SecurityTestConfig.class})
class InternalCallbackControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private ReviewService reviewService;

    @Test
    void shouldReturnOkWhenTokenValidAndTaskExists() throws Exception {
        TaskDetailResponse response = new TaskDetailResponse();
        when(reviewService.handleCallback(any())).thenReturn(Optional.of(response));

        ReviewCallbackRequest request = new ReviewCallbackRequest();
        request.setTaskId("task-1");
        request.setSuccess(true);

        mockMvc.perform(post("/api/internal/review/callback")
                        .header("X-API-Key", "test-key")
                        .header("X-Callback-Token", "callback-token")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk());
    }

    @Test
    void shouldReturnUnauthorizedWhenTokenInvalid() throws Exception {
        ReviewCallbackRequest request = new ReviewCallbackRequest();
        request.setTaskId("task-1");
        request.setSuccess(true);

        mockMvc.perform(post("/api/internal/review/callback")
                        .header("X-API-Key", "test-key")
                        .header("X-Callback-Token", "wrong")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void shouldReturnNotFoundWhenTaskMissing() throws Exception {
        when(reviewService.handleCallback(any())).thenReturn(Optional.empty());

        ReviewCallbackRequest request = new ReviewCallbackRequest();
        request.setTaskId("task-404");
        request.setSuccess(false);

        mockMvc.perform(post("/api/internal/review/callback")
                        .header("X-API-Key", "test-key")
                        .header("X-Callback-Token", "callback-token")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isNotFound());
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
