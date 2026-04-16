package com.acme.review.entity;

import com.acme.review.dto.ReviewMode;
import com.acme.review.dto.ReviewSyncRequest;
import jakarta.persistence.*;

import java.time.Instant;

@Entity
@Table(name = "review_task")
public class ReviewTask {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "task_id", nullable = false, unique = true)
    private String taskId;

    private String projectId;
    private String projectName;
    private String submitter;

    @Enumerated(EnumType.STRING)
    private ReviewTaskStatus status;

    private String mode;
    private String priority;
    private String traceId;

    private String handoffDecision;
    private String handoffOperator;
    private String handoffComment;
    private Instant handoffHandledAt;

    private Instant createdAt;
    private Instant updatedAt;

    public static ReviewTask fromRequest(String taskId, ReviewSyncRequest request) {
        ReviewTask task = new ReviewTask();
        task.setTaskId(taskId);
        task.setProjectId(request.getProjectId());
        task.setProjectName(request.getProjectName());
        task.setStatus(ReviewTaskStatus.PENDING);
        task.setMode(request.getMode() != null ? request.getMode().name() : ReviewMode.SYNC.name());
        return task;
    }

    @PrePersist
    public void prePersist() {
        Instant now = Instant.now();
        this.createdAt = now;
        this.updatedAt = now;
    }

    @PreUpdate
    public void preUpdate() {
        this.updatedAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getTaskId() {
        return taskId;
    }

    public void setTaskId(String taskId) {
        this.taskId = taskId;
    }

    public String getProjectId() {
        return projectId;
    }

    public void setProjectId(String projectId) {
        this.projectId = projectId;
    }

    public String getProjectName() {
        return projectName;
    }

    public void setProjectName(String projectName) {
        this.projectName = projectName;
    }

    public String getSubmitter() {
        return submitter;
    }

    public void setSubmitter(String submitter) {
        this.submitter = submitter;
    }

    public ReviewTaskStatus getStatus() {
        return status;
    }

    public void setStatus(ReviewTaskStatus status) {
        this.status = status;
    }

    public String getMode() {
        return mode;
    }

    public void setMode(String mode) {
        this.mode = mode;
    }

    public String getPriority() {
        return priority;
    }

    public void setPriority(String priority) {
        this.priority = priority;
    }

    public String getTraceId() {
        return traceId;
    }

    public void setTraceId(String traceId) {
        this.traceId = traceId;
    }

    public String getHandoffDecision() {
        return handoffDecision;
    }

    public void setHandoffDecision(String handoffDecision) {
        this.handoffDecision = handoffDecision;
    }

    public String getHandoffOperator() {
        return handoffOperator;
    }

    public void setHandoffOperator(String handoffOperator) {
        this.handoffOperator = handoffOperator;
    }

    public String getHandoffComment() {
        return handoffComment;
    }

    public void setHandoffComment(String handoffComment) {
        this.handoffComment = handoffComment;
    }

    public Instant getHandoffHandledAt() {
        return handoffHandledAt;
    }

    public void setHandoffHandledAt(Instant handoffHandledAt) {
        this.handoffHandledAt = handoffHandledAt;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(Instant createdAt) {
        this.createdAt = createdAt;
    }

    public Instant getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(Instant updatedAt) {
        this.updatedAt = updatedAt;
    }
}
