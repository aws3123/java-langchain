package com.acme.review.repository;

import com.acme.review.entity.ReviewTask;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface ReviewTaskRepository extends JpaRepository<ReviewTask, Long> {
    Optional<ReviewTask> findByTaskId(String taskId);
}
