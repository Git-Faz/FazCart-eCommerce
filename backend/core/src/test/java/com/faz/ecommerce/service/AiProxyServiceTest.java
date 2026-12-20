package com.faz.ecommerce.service;

import com.faz.ecommerce.dto.AiChatRequest;
import com.faz.ecommerce.dto.AiSearchRequest;
import com.faz.ecommerce.exception.AiServiceUnavailableException;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class AiProxyServiceTest {

    @Test
    void forwardsSearchToAiWithInternalTokenAndDefaultLimit() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://ai.test");
        MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
        AiProxyService service = new AiProxyService(builder.build(), "service-secret", 2);
        server.expect(requestTo("http://ai.test/internal/ai/search"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("Authorization", "Bearer service-secret"))
                .andExpect(content().json("{\"query\":\"laptop\",\"limit\":10}"))
                .andRespond(withSuccess("{\"products\":[]}", org.springframework.http.MediaType.APPLICATION_JSON));

        assertEquals(0, service.search(new AiSearchRequest("laptop", null)).products().size());
        server.verify();
    }

    @Test
    void forwardsChatAndMapsAiUnavailableToControlledFailure() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://ai.test");
        MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
        AiProxyService service = new AiProxyService(builder.build(), "service-secret", 2);
        server.expect(requestTo("http://ai.test/internal/ai/chat"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().json("{\"question\":\"compare\",\"limit\":8}"))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE));

        assertThrows(
                AiServiceUnavailableException.class,
                () -> service.chat(new AiChatRequest("compare", null))
        );
        server.verify();
    }
}
