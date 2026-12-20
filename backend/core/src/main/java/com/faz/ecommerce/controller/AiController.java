package com.faz.ecommerce.controller;

import com.faz.ecommerce.dto.AiChatRequest;
import com.faz.ecommerce.dto.AiChatResponse;
import com.faz.ecommerce.dto.AiSearchRequest;
import com.faz.ecommerce.dto.AiSearchResponse;
import com.faz.ecommerce.service.AiProxyService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AiController {

    private final AiProxyService aiProxyService;

    @PostMapping(value = "/search", consumes = MediaType.APPLICATION_JSON_VALUE)
    public AiSearchResponse search(@Valid @RequestBody AiSearchRequest request) {
        return aiProxyService.search(request);
    }

    @PostMapping(value = "/chat", consumes = MediaType.APPLICATION_JSON_VALUE)
    public AiChatResponse chat(@Valid @RequestBody AiChatRequest request) {
        return aiProxyService.chat(request);
    }
}
