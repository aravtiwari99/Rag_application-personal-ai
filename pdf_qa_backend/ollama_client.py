import ollama
import re

def ask_ollama(context, question):
    prompt = f"""You are a helpful assistant.
Based only on the following context, answer the question.
If your answer contains code, please wrap it in ```language``` blocks.
For example:
```python
def example():
    return "This is code"
```

And for theory/explanations, write them normally without code blocks.

Context:
{context}

Question: {question}

Answer:"""

    response = ollama.chat(
        model="llama3",
        messages=[{"role": "user", "content": prompt}]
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
