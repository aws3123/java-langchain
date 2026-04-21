package com.acme.review.health;

import com.acme.review.config.PythonClientProperties;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import java.time.Duration;

@Component("python")
public class PythonHealthIndicator implements HealthIndicator {

    private final WebClient pythonWebClient;
    private final PythonClientProperties pythonClientProperties;

    public PythonHealthIndicator(WebClient pythonWebClient, PythonClientProperties pythonClientProperties) {
        this.pythonWebClient = pythonWebClient;
        this.pythonClientProperties = pythonClientProperties;
    }

    @Override
    public Health health() {
        try {
            pythonWebClient.get()
                    .uri("/ai/health")
                    .retrieve()
                    .toBodilessEntity()
                    .block(Duration.ofMillis(Math.max(1000, pythonClientProperties.getTimeoutMs())));
            return Health.up().withDetail("baseUrl", pythonClientProperties.getBaseUrl()).build();
        } catch (Exception ex) {
            return Health.down(ex).withDetail("baseUrl", pythonClientProperties.getBaseUrl()).build();
        }
    }
}
