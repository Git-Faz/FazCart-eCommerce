package com.faz.ecommerce.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

public record AiChatResponse(
        String answer,
        @JsonProperty("source_product_ids") List<Long> sourceProductIds
) {
}
