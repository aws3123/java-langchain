package com.acme.review.controller;

import com.acme.review.config.SecurityProperties;
import com.acme.review.dto.ReviewCallbackRequest;
import com.acme.review.dto.TaskDetailResponse;
import com.acme.review.service.ReviewService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/internal/review")
public class InternalCallbackController {

    private final ReviewService reviewService;
    private final SecurityProperties securityProperties;

    public InternalCallbackController(ReviewService reviewService, SecurityProperties securityProperties) {
        this.reviewService = reviewService;
        this.securityProperties = securityProperties;
    }

    @PostMapping("/callback")
    public ResponseEntity<TaskDetailResponse> callback(
            @RequestHeader(value = "X-Callback-Token", required = false) String callbackToken,
            @RequestBody ReviewCallbackRequest request
    ) {
        if (callbackToken == null || !callbackToken.equals(securityProperties.callbackToken())) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).build();
        }

        return reviewService.handleCallback(request)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }
}
