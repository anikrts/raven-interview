from sentence_transformers import SentenceTransformer, util
import torch
from bs4 import BeautifulSoup

# Initialize the Jina Embedding Model V3
model_name = "jinaai/jina-embeddings-v3"
model = SentenceTransformer(model_name, trust_remote_code=True)

def calculate_text_confidence(text, page_tokens):
    """
    Finds tokens in page_tokens that match `text`
    and averages their confidences.
    """
    if not text:
        return 0.0
    
    matched_confs = []
    text_lower = text.lower()
    for token in page_tokens:
        tok_text = token["text"].lower()
        if len(tok_text) > 1 and (tok_text in text_lower or text_lower in tok_text):
            matched_confs.append(token["confidence"])
            
    if matched_confs:
        return sum(matched_confs) / len(matched_confs)
    return 0.5 # fallback if no tokens match perfectly

def heuristic_key_value_grouping(document_data):
    """
    Extracts key-value pairs. Parses HTML for tables, and uses proximity for standalone text.
    """
    extracted_pairs = []
    
    for page in document_data:
        elements = page["elements"]
        
        text_elements = []
        for el in elements:
            if el["type"] == "table":
                # Parse HTML table
                soup = BeautifulSoup(el["html"], 'html.parser')
                rows = soup.find_all('tr')
                for row in rows:
                    cols = row.find_all(['td', 'th'])
                    if len(cols) == 2:
                        key = cols[0].get_text(strip=True)
                        val = cols[1].get_text(strip=True)
                        if key and val:
                            key_conf = calculate_text_confidence(key, page["tokens"])
                            val_conf = calculate_text_confidence(val, page["tokens"])
                            avg_conf = (key_conf + val_conf) / 2.0
                            
                            extracted_pairs.append({
                                "key": key,
                                "value": val,
                                "provenance": {
                                    "page_number": page["page"],
                                    "bbox": el["bbox"]  # Using table bbox
                                },
                                "ocr_confidence": avg_conf
                            })
                    elif len(cols) > 2:
                        key = cols[0].get_text(strip=True)
                        val = " | ".join([c.get_text(strip=True) for c in cols[1:]])
                        if key and val:
                            key_conf = calculate_text_confidence(key, page["tokens"])
                            val_conf = calculate_text_confidence(val, page["tokens"])
                            avg_conf = (key_conf + val_conf) / 2.0
                            
                            extracted_pairs.append({
                                "key": key,
                                "value": val,
                                "provenance": {
                                    "page_number": page["page"],
                                    "bbox": el["bbox"]
                                },
                                "ocr_confidence": avg_conf
                            })
            elif el["type"] == "text":
                text_elements.append(el)
                
        # Anchor-based spatial extraction
        def is_anchor(text):
            text = text.strip()
            # If it ends with a colon, it's definitely a key
            if text.endswith(':'): return True
            # Common datasheet keys
            known_keys = ['revision', 'service', 'project', 'client', 'unit', 'pump type', 'driver type', 'design temperature', 'suction pressure', 'discharge pressure', 'minimum flowrate', 'normal flowrate', 'minimum flow', 'normal flow', 'flow rate', 'flowrate']
            text_lower = text.lower()
            for k in known_keys:
                if text_lower.startswith(k) or k == text_lower:
                    return True
            # Very short all-caps words are often keys
            if text.isupper() and 3 <= len(text) <= 15 and not any(char.isdigit() for char in text): return True
            return False

        anchors = [el for el in text_elements if is_anchor(el['text'])]
        used_values = set()

        for anchor in anchors:
            anchor_bbox = anchor['bbox']
            best_val = None
            best_dist = float('inf')
            best_type = None # 'right' or 'below'

            # Search for best value
            for el in text_elements:
                if el == anchor or id(el) in used_values: continue
                el_bbox = el['bbox']
                
                # Check Right
                y_overlap = max(0, min(anchor_bbox[3], el_bbox[3]) - max(anchor_bbox[1], el_bbox[1]))
                if y_overlap > 0 and el_bbox[0] >= anchor_bbox[2]:
                    dist = el_bbox[0] - anchor_bbox[2]
                    if dist < best_dist and dist < 300: # max search radius
                        best_dist = dist
                        best_val = el
                        best_type = 'right'
                
                # Check Below (if nothing immediately to the right)
                if best_type != 'right':
                    x_overlap = max(0, min(anchor_bbox[2], el_bbox[2]) - max(anchor_bbox[0], el_bbox[0]))
                    if x_overlap > 0 and el_bbox[1] >= anchor_bbox[3]:
                        dist = el_bbox[1] - anchor_bbox[3]
                        if dist < best_dist and dist < 100: # vertical search radius tighter
                            best_dist = dist
                            best_val = el
                            best_type = 'below'

            if best_val:
                used_values.add(id(best_val))
                # Spatial penalty: lose 1% confidence for every 10 pixels of distance
                spatial_penalty = max(0.0, min(1.0, best_dist / 1000.0))
                raw_conf = (anchor['confidence'] + best_val['confidence']) / 2.0
                final_conf = raw_conf * (1.0 - spatial_penalty)

                # Combine bbox
                min_x = min(anchor_bbox[0], best_val['bbox'][0])
                min_y = min(anchor_bbox[1], best_val['bbox'][1])
                max_x = max(anchor_bbox[2], best_val['bbox'][2])
                max_y = max(anchor_bbox[3], best_val['bbox'][3])

                key_clean = anchor['text'].rstrip(':').strip()
                extracted_pairs.append({
                    "key": key_clean,
                    "value": best_val['text'],
                    "provenance": {
                        "page_number": page["page"],
                        "bbox": [min_x, min_y, max_x, max_y]
                    },
                    "ocr_confidence": final_conf
                })
                
    return extracted_pairs

def query_fields(extracted_pairs, queries):
    """
    Find best matching key using Jina Embeddings V3.
    """
    if not extracted_pairs:
        return []
        
    results = []
    keys = [pair["key"] for pair in extracted_pairs]
    key_embeddings = model.encode(keys, convert_to_tensor=True)
    
    for query in queries:
        query_embedding = model.encode(query, convert_to_tensor=True)
        cosine_scores = util.cos_sim(query_embedding, key_embeddings)[0]
        
        # Find top 3 matches instead of just 1
        top_indices = torch.topk(cosine_scores, k=min(3, len(extracted_pairs))).indices.tolist()
        
        for best_idx in top_indices:
            best_score = cosine_scores[best_idx].item()
            best_pair = extracted_pairs[best_idx]
            
            # Substring boost: if exact substring match, boost the semantic score
            q_lower = query.lower().replace(" ", "")
            k_lower = best_pair["key"].lower().replace(" ", "")
            if q_lower in k_lower or k_lower in q_lower:
                best_score = max(best_score, 0.85)
            
            # Only include if semantic similarity is reasonably high
            if best_score < 0.4:
                continue
                
            overall_confidence = (best_pair["ocr_confidence"] + best_score) / 2.0
            
            results.append({
                "query": query,
                "matched_key": best_pair["key"],
                "extracted_value": best_pair["value"],
                "provenance": best_pair["provenance"],
                "confidence": {
                    "ocr_score": best_pair["ocr_confidence"],
                    "semantic_similarity": best_score,
                    "overall_score": overall_confidence
                }
            })
            
        # Sort results by overall score descending, then by page number ascending (tie breaker)
        results.sort(key=lambda x: (x["confidence"]["overall_score"], -x["provenance"]["page_number"]), reverse=True)
        
    return results
