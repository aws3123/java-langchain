package com.acme.review.entity;

import com.acme.review.dto.ReviewSyncResponse;
import jakarta.persistence.*;

import java.time.Instant;

@Entity
@Table(name = "review_result")
public class ReviewResult {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "task_id", referencedColumnName = "task_id")
    private ReviewTask task;

    private Double riskScore;
    private String riskSummary;
    private boolean needHumanReview;

    @Lob
    private String details;

    @Lob
    private String logs;

    private String errorCode;
    private String errorMessage;

    private Instant createdAt;

    public static ReviewResult fromResponse(ReviewTask task, ReviewSyncResponse response) {
        ReviewResult result = new ReviewResult();
        result.setTask(task);
        result.setRiskScore(response.getRiskScore());
        result.setRiskSummary(response.getRiskSummary());
        result.setNeedHumanReview(response.isNeedHumanReview());
        result.setDetails(String.join("\n", response.getDetails()));
        return result;
    }

    @PrePersist
    public void prePersist() {
        this.createdAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public ReviewTask getTask() {
        return task;
    }

    public void setTask(ReviewTask task) {
        this.task = task;
    }

    public Double getRiskScore() {
        return riskScore;
    }

    public void setRiskScore(Double riskScore) {
        this.riskScore = riskScore;
    }

    public String getRiskSummary() {
        return riskSummary;
    }

    public void setRiskSummary(String riskSummary) {
        this.riskSummary = riskSummary;
    }

    public boolean isNeedHumanReview() {
        return needHumanReview;
    }

    public void setNeedHumanReview(boolean needHumanReview) {
        this.needHumanReview = needHumanReview;
    }

    public String getDetails() {
        return details;
    }

    public void setDetails(String details) {
        this.details = details;
    }

    public String getLogs() {
        return logs;
    }

    public void setLogs(String logs) {
        this.logs = logs;
    }

    public String getErrorCode() {
        return errorCode;
    }

    public void setErrorCode(String errorCode) {
        this.errorCode = errorCode;
    }

    public String getErrorMessage() {
        return errorMessage;
    }

    public void setErrorMessage(String errorMessage) {
        this.errorMessage = errorMessage;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(Instant createdAt) {
        this.createdAt = createdAt;
    }
}
