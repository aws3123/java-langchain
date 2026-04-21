package com.acme.review;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class ReviewBackendApplication {

    public static void main(String[] args) {
        SpringApplication.run(ReviewBackendApplication.class, args);
    }
}
