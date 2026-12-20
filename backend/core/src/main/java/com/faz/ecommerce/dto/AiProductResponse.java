package com.faz.ecommerce.dto;

import java.util.List;

public record AiProductResponse(
        Long id,
        String name,
        Long price,
        String description,
        List<String> categories,
        Integer stock,
        String imageUrl
) {
}
