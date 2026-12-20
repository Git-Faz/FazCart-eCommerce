package com.faz.ecommerce.service;

import java.util.concurrent.Semaphore;

import com.faz.ecommerce.dto.AiChatRequest;
import com.faz.ecommerce.dto.AiChatResponse;
import com.faz.ecommerce.dto.AiSearchRequest;
import com.faz.ecommerce.dto.AiSearchResponse;
import com.faz.ecommerce.exception.AiServiceUnavailableException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Service
@Slf4j
public class AiProxyService {

    private final RestClient restClient;
    private final String internalToken;
    private final Semaphore requestSlots;

    public AiProxyService(
            RestClient aiRestClient,
            @Value("${ai.internal-api-token:}") String internalToken,
            @Value("${ai.max-concurrent-requests:8}") int maxConcurrentRequests
    ) {
        this.restClient = aiRestClient;
        this.internalToken = internalToken;
        this.requestSlots = new Semaphore(Math.max(1, Math.min(32, maxConcurrentRequests)));
    }

    public AiSearchResponse search(AiSearchRequest request) {
        AiSearchRequest upstreamRequest = new AiSearchRequest(
                request.query(), request.limit() == null ? 10 : request.limit()
        );
        return callAi("/internal/ai/search", upstreamRequest, AiSearchResponse.class);
    }

    public AiChatResponse chat(AiChatRequest request) {
        AiChatRequest upstreamRequest = new AiChatRequest(
                request.question(), request.limit() == null ? 8 : request.limit()
        );
        return callAi("/internal/ai/chat", upstreamRequest, AiChatResponse.class);
    }

    private <T> T callAi(String path, Object request, Class<T> responseType) {
        if (internalToken.isBlank() || !requestSlots.tryAcquire()) {
            throw new AiServiceUnavailableException();
        }
        try {
            T response = restClient.post()
                    .uri(path)
                    .contentType(MediaType.APPLICATION_JSON)
                    .accept(MediaType.APPLICATION_JSON)
                    .header("Authorization", "Bearer " + internalToken)
                    .body(request)
                    .retrieve()
                    .body(responseType);
            if (response == null) {
                throw new AiServiceUnavailableException();
            }
            return response;
        } catch (RestClientException exception) {
            log.warn("AI service request failed: {}", exception.getClass().getSimpleName());
            throw new AiServiceUnavailableException(exception);
        } finally {
            requestSlots.release();
        }
    }
}
