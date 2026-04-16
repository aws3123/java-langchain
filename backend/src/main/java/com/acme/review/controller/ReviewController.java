package com.acme.review.controller;

import com.acme.review.dto.ReviewAsyncResponse;
import com.acme.review.dto.ReviewMode;
import com.acme.review.dto.ReviewSyncRequest;
import com.acme.review.dto.ReviewSyncResponse;
import com.acme.review.service.ReviewService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/review")
@Validated
public class ReviewController {

    private final ReviewService reviewService;

    public ReviewController(ReviewService reviewService) {
        this.reviewService = reviewService;
    }

    @PostMapping("/sync")
    public ResponseEntity<ReviewSyncResponse> runSyncReview(@Valid @RequestBody ReviewSyncRequest request) {
        if (request.getMode() != ReviewMode.SYNC) {
            throw new IllegalArgumentException("Only SYNC mode is supported in this endpoint");
        }
        ReviewSyncResponse response = reviewService.runSyncReview(request);
        return ResponseEntity.ok(response);
    }

    @PostMapping("/async")
    public ResponseEntity<ReviewAsyncResponse> runAsyncReview(@Valid @RequestBody ReviewSyncRequest request) {
        if (request.getMode() != ReviewMode.ASYNC) {
            throw new IllegalArgumentException("Only ASYNC mode is supported in this endpoint");
        }
        ReviewAsyncResponse response = reviewService.runAsyncReview(request);
        return ResponseEntity.accepted().body(response);
    }
}
