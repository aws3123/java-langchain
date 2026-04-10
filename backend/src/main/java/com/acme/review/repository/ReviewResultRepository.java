package com.acme.review.repository;

import com.acme.review.entity.ReviewResult;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ReviewResultRepository extends JpaRepository<ReviewResult, Long> {
}
