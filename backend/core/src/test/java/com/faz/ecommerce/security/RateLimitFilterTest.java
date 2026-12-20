package com.faz.ecommerce.security;

import jakarta.servlet.FilterChain;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.util.ReflectionTestUtils;

import static org.junit.jupiter.api.Assertions.assertEquals;

class RateLimitFilterTest {

    @Test
    void aiRoutesUseTheirOwnConfiguredRateBucket() throws Exception {
        RateLimitFilter filter = new RateLimitFilter();
        ReflectionTestUtils.setField(filter, "aiRequestsPerMinute", 2);

        for (int requestNumber = 0; requestNumber < 2; requestNumber++) {
            MockHttpServletResponse response = send(filter, "/api/ai/search");
            assertEquals(200, response.getStatus());
        }
        assertEquals(429, send(filter, "/api/ai/chat").getStatus());

        // The AI bucket is independent from the ordinary Core API bucket.
        assertEquals(200, send(filter, "/api/products").getStatus());
    }

    private MockHttpServletResponse send(RateLimitFilter filter, String path) throws Exception {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.setRequestURI(path);
        request.setRemoteAddr("127.0.0.1");
        MockHttpServletResponse response = new MockHttpServletResponse();
        FilterChain chain = (servletRequest, servletResponse) ->
                ((MockHttpServletResponse) servletResponse).setStatus(200);
        filter.doFilter(request, response, chain);
        return response;
    }
}
