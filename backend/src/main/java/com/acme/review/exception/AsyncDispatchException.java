package com.acme.review.exception;

public class AsyncDispatchException extends RuntimeException {

    private final String taskId;

    public AsyncDispatchException(String taskId, String message) {
        super(message);
        this.taskId = taskId;
    }

    public AsyncDispatchException(String taskId, String message, Throwable cause) {
        super(message, cause);
        this.taskId = taskId;
    }

    public String getTaskId() {
        return taskId;
    }
}
