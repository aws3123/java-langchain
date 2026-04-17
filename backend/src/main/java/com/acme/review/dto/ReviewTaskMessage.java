package com.acme.review.dto;

public record ReviewTaskMessage(
        String taskId,
        String projectId,
        String projectName,
        String traceId,
        String mode
) {
}
