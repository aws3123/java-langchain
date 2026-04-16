package com.acme.review.dto;

import com.acme.review.entity.ReviewResult;
import com.acme.review.entity.ReviewTask;

import java.time.Instant;

public class TaskDetailResponse {

    private TaskInfo task;
    private ResultInfo result;

    public static TaskDetailResponse from(ReviewTask task, ReviewResult result) {
        TaskDetailResponse response = new TaskDetailResponse();
        response.setTask(TaskInfo.from(task));
        response.setResult(ResultInfo.from(result));
        return response;
    }

    public TaskInfo getTask() {
        return task;
    }

    public void setTask(TaskInfo task) {
        this.task = task;
    }

    public ResultInfo getResult() {
        return result;
    }

    public void setResult(ResultInfo result) {
        this.result = result;
    }

    public static class TaskInfo {
        private String taskId;
        private String projectId;
        private String projectName;
        private String status;
        private String mode;
        private String handoffDecision;
        private String handoffOperator;
        private String handoffComment;
        private Instant handoffHandledAt;
        private Instant createdAt;
        private Instant updatedAt;

        public static TaskInfo from(ReviewTask task) {
            TaskInfo info = new TaskInfo();
            info.setTaskId(task.getTaskId());
            info.setProjectId(task.getProjectId());
            info.setProjectName(task.getProjectName());
            info.setStatus(task.getStatus() != null ? task.getStatus().name() : null);
            info.setMode(task.getMode());
            info.setHandoffDecision(task.getHandoffDecision());
            info.setHandoffOperator(task.getHandoffOperator());
            info.setHandoffComment(task.getHandoffComment());
            info.setHandoffHandledAt(task.getHandoffHandledAt());
            info.setCreatedAt(task.getCreatedAt());
            info.setUpdatedAt(task.getUpdatedAt());
            return info;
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

        public String getStatus() {
            return status;
        }

        public void setStatus(String status) {
            this.status = status;
        }

        public String getMode() {
            return mode;
        }

        public void setMode(String mode) {
            this.mode = mode;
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

    public static class ResultInfo {
        private Double riskScore;
        private String riskSummary;
        private boolean needHumanReview;
        private String errorCode;
        private String errorMessage;
        private Instant createdAt;

        public static ResultInfo from(ReviewResult result) {
            if (result == null) {
                return null;
            }
            ResultInfo info = new ResultInfo();
            info.setRiskScore(result.getRiskScore());
            info.setRiskSummary(result.getRiskSummary());
            info.setNeedHumanReview(result.isNeedHumanReview());
            info.setErrorCode(result.getErrorCode());
            info.setErrorMessage(result.getErrorMessage());
            info.setCreatedAt(result.getCreatedAt());
            return info;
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
}
