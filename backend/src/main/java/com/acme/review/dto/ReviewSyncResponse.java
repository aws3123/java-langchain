package com.acme.review.dto;

import java.util.List;

public class ReviewSyncResponse {

    private String taskId;
    private double riskScore;
    private String riskSummary;
    private boolean needHumanReview;
    private List<String> details;

    public ReviewSyncResponse() {
    }

    public ReviewSyncResponse(String taskId, double riskScore, String riskSummary, boolean needHumanReview, List<String> details) {
        this.taskId = taskId;
        this.riskScore = riskScore;
        this.riskSummary = riskSummary;
        this.needHumanReview = needHumanReview;
        this.details = details;
    }

    public String getTaskId() {
        return taskId;
    }

    public void setTaskId(String taskId) {
        this.taskId = taskId;
    }

    public double getRiskScore() {
        return riskScore;
    }

    public void setRiskScore(double riskScore) {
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

    public List<String> getDetails() {
        return details;
    }

    public void setDetails(List<String> details) {
        this.details = details;
    }
}
