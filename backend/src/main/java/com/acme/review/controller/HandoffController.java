package com.acme.review.controller;

import com.acme.review.dto.HandoffRequest;
import com.acme.review.dto.TaskDetailResponse;
import com.acme.review.service.ReviewService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/review/handoff")
public class HandoffController {

    private final ReviewService reviewService;

    public HandoffController(ReviewService reviewService) {
        this.reviewService = reviewService;
    }

    @GetMapping("/{taskId}")
    public ResponseEntity<TaskDetailResponse> getHandoff(@PathVariable String taskId) {
        return reviewService.getHandoff(taskId)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }

    @PostMapping("/{taskId}")
    public ResponseEntity<TaskDetailResponse> submitHandoff(@PathVariable String taskId, @RequestBody HandoffRequest request) {
        return reviewService.submitHandoff(taskId, request)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }
}
