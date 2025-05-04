import ollama
import re
import base64

def ask_ollama(question, context=None, image_base64=None, model="llama3"):
    """
    Query Ollama with optional context and image attachment
    
    Args:
        question (str): The prompt/question
        context (str, optional): Additional context for the question
        image_base64 (str, optional): Base64 encoded image
        model (str): The model to use (default: llama3)
    
    Returns:
        list: List of response dictionaries with type ('theory' or 'code')
    """
    try:
        # Build the prompt based on available inputs
        if context and image_base64:
            prompt = f"""You are a helpful assistant with image understanding capabilities.
Based on the following context and image, answer the question.
For code, wrap it in ```language``` blocks. For theory/explanations, write normally.

Context:
{context}

Image Description: [Attached image]

Question: {question}

Answer:"""
        elif context:
            prompt = f"""You are a helpful assistant.
Based only on the following context, answer the question.
For code, wrap it in ```language``` blocks. For theory/explanations, write normally.

Context:
{context}

Question: {question}

Answer:"""
        elif image_base64:
            prompt = f"""You are a helpful assistant with image understanding capabilities.
Analyze this image and answer the question.
For code, wrap it in ```language``` blocks. For theory/explanations, write normally.

Question: {question}

Answer:"""
        else:
            prompt = f"""You are a helpful assistant.
Answer the following question.
For code, wrap it in ```language``` blocks. For theory/explanations, write normally.

Question: {question}

Answer:"""

        # Prepare messages for Ollama
        messages = [{"role": "user", "content": prompt}]
        
        # Add image if provided
        if image_base64:
            messages[0]["images"] = [image_base64]

        # Get response from Ollama
        response = ollama.chat(
            model=model,
            messages=messages
        )

        content = response['message']['content']
        
        # Split the response into theory and code parts
        parts = []
        current_part = {"type": "theory", "content": ""}
        
        # Find all code blocks
        code_blocks = re.finditer(r'```(\w+)?\n(.*?)```', content, re.DOTALL)
        last_end = 0
        
        for match in code_blocks:
            # Add theory before code block
            theory_text = content[last_end:match.start()].strip()
            if theory_text:
                parts.append({"type": "theory", "content": theory_text})
            
            # Add code block
            language = match.group(1) or "text"
            code = match.group(2).strip()
            parts.append({"type": "code", "language": language, "content": code})
            
            last_end = match.end()
        
        # Add remaining theory after last code block
        remaining_text = content[last_end:].strip()
        if remaining_text:
            parts.append({"type": "theory", "content": remaining_text})
        
        return parts

    except Exception as e:
        print(f"Error in ask_ollama: {str(e)}")
        return [{"type": "error", "content": f"Error processing request: {str(e)}"}]