export interface AiProduct {
  id: number;
  name: string;
  price: number;
  description: string;
  categories: string[];
  stock: number;
  imageUrl: string;
}

export interface AiSearchResponse {
  products: AiProduct[];
}

export interface AiChatRequest {
  question: string;
  limit: number;
}

export interface AiChatResponse {
  answer: string;
  source_product_ids: number[];
}
