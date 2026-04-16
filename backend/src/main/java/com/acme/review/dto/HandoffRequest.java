package com.acme.review.dto;

public class HandoffRequest {
    private HandoffDecision decision;
    private String operator;
    private String comment;

    public HandoffDecision getDecision() {
        return decision;
    }

    public void setDecision(HandoffDecision decision) {
        this.decision = decision;
    }

    public String getOperator() {
        return operator;
    }

    public void setOperator(String operator) {
        this.operator = operator;
    }

    public String getComment() {
        return comment;
    }

    public void setComment(String comment) {
        this.comment = comment;
    }
}
