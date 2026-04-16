package com.acme.review.repository;

import com.acme.review.entity.ReviewResult;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface ReviewResultRepository extends JpaRepository<ReviewResult, Long> {
    Optional<ReviewResult> findByTask_TaskId(String taskId);
}
