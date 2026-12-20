package com.faz.ecommerce.controller;

import com.faz.ecommerce.config.SecurityConfig;
import com.faz.ecommerce.security.JwtAuthenticationFilter;
import com.faz.ecommerce.security.JwtUtil;
import com.faz.ecommerce.service.AiProxyService;
import com.faz.ecommerce.service.CustomUserDetailsService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import static org.mockito.BDDMockito.given;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(AiController.class)
@AutoConfigureMockMvc
@Import({SecurityConfig.class, JwtAuthenticationFilter.class})
@ActiveProfiles("test")
class AiControllerSecurityTests {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private AiProxyService aiProxyService;

    @MockBean
    private JwtUtil jwtUtil;

    @MockBean
    private CustomUserDetailsService customUserDetailsService;

    @Test
    void aiRoutesRequireCoreAuthentication() throws Exception {
        mockMvc.perform(post("/api/ai/search")
                        .contentType("application/json")
                        .content("{\"query\":\"laptop\"}"))
                .andExpect(status().isForbidden());
    }

    @Test
    void authenticatedCoreUserCanCallAiRoute() throws Exception {
        given(aiProxyService.search(org.mockito.ArgumentMatchers.any()))
                .willReturn(new com.faz.ecommerce.dto.AiSearchResponse(java.util.List.of()));

        mockMvc.perform(post("/api/ai/search")
                        .with(user("customer"))
                        .contentType("application/json")
                        .content("{\"query\":\"laptop\"}"))
                .andExpect(status().isOk());
    }
}
