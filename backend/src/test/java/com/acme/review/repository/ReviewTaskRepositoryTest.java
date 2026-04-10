package com.acme.review.repository;

import com.acme.review.entity.ReviewTask;
import com.acme.review.entity.ReviewTaskStatus;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;

import static org.assertj.core.api.Assertions.assertThat;

@DataJpaTest
class ReviewTaskRepositoryTest {

    @Autowired
    private ReviewTaskRepository reviewTaskRepository;

    @Test
    void shouldPersistAndFindByTaskId() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-123");
        task.setProjectId("proj-1");
        task.setStatus(ReviewTaskStatus.PENDING);

        reviewTaskRepository.save(task);

        assertThat(reviewTaskRepository.findByTaskId("task-123"))
                .isPresent()
                .get()
                .extracting(ReviewTask::getStatus)
                .isEqualTo(ReviewTaskStatus.PENDING);
    }
}
