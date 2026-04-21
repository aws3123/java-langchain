package com.acme.review.controller;

import com.acme.review.dto.TaskDetailResponse;
import com.acme.review.service.ReviewService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/review/tasks")
public class TaskController {

    private final ReviewService reviewService;

    public TaskController(ReviewService reviewService) {
        this.reviewService = reviewService;
    }

    @GetMapping("/{taskId}")
    public ResponseEntity<TaskDetailResponse> getTask(@PathVariable String taskId) {
        return reviewService.getTaskDetail(taskId)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.notFound().build());
    }
}
