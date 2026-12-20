package com.faz.ecommerce.exception;

public class AiServiceUnavailableException extends RuntimeException {
    public AiServiceUnavailableException() {
        super("AI service is temporarily unavailable");
    }

    public AiServiceUnavailableException(Throwable cause) {
        super("AI service is temporarily unavailable", cause);
    }
}
