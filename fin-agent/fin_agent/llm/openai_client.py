from openai import OpenAI
from fin_agent.llm.base import LLMBase

class OpenAICompatibleClient(LLMBase):
    def __init__(self, api_key, base_url, model, default_headers=None):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            default_headers=default_headers
        )
        self.model = model

    def chat(self, messages, tools=None, tool_choice=None, stream=False):
        """
        Send a chat completion request to an OpenAI-compatible API.
        """
        # Ensure messages are serializable
        sanitized_messages = []
        for msg in messages:
            if isinstance(msg, dict):
                sanitized_messages.append(msg)
            elif hasattr(msg, 'model_dump'): # Pydantic/OpenAI v1 objects
                # Check if model_dump returns dict directly or needs arguments
                try:
                    sanitized_messages.append(msg.model_dump())
                except:
                    # Fallback for some objects that might not work with empty model_dump
                    sanitized_messages.append(msg)
            elif hasattr(msg, 'to_dict'): # Our custom objects or legacy objects
                sanitized_messages.append(msg.to_dict())
            else:
                # Fallback for OpenAI objects from library if they don't have model_dump exposed directly
                # or if it's a simple object. 
                # Try to use __dict__ if available, but be careful
                try:
                    # For OpenAI ChatCompletionMessage, it might be safer to let the library handle it
                    # IF the library supports it. But our custom Message class definitely needs conversion.
                    # If we are here, it's an unknown object.
                    sanitized_messages.append(msg) 
                except:
                    sanitized_messages.append(msg)

        params = {
            "model": self.model,
            "messages": sanitized_messages,
            "stream": stream
        }
        
        if tools:
            params["tools"] = tools
        if tool_choice:
            params["tool_choice"] = tool_choice

        try:
            response = self.client.chat.completions.create(**params)
            
            if stream:
                return self._handle_stream(response)
            else:
                return response.choices[0].message
                
        except Exception as e:
            # print(f"Error calling LLM API: {e}") # Let caller handle logging
            raise e
            
    def _handle_stream(self, response_stream):
        """
        Handle streaming response from OpenAI.
        Yields content chunks for display, and finally returns a constructed message object.
        
        NOTE: Some APIs (like Qwen) have a bug where they send the FULL accumulated content
        in each chunk instead of incremental deltas. We detect and fix this behavior.
        """
        import sys
        collected_content = []
        collected_tool_calls = {} # index -> tool_call_data
        
        # Track accumulated content to detect if API is sending full content vs deltas
        accumulated_content = ""
        last_content_length = 0
        is_incremental = None  # None=unknown, True=incremental, False=full-content-per-chunk
        
        # Simulated Message Object structure to match OpenAI's object for compatibility
        class Message:
            def __init__(self, role, content, tool_calls=None):
                self.role = role
                self.content = content
                self.tool_calls = tool_calls
            
            def model_dump(self):
                return {
                    "role": self.role,
                    "content": self.content,
                    "tool_calls": [tc.model_dump() for tc in self.tool_calls] if self.tool_calls else None
                }
            
            def to_dict(self):
                return self.model_dump()

        class ToolCall:
            def __init__(self, id, type, function):
                self.id = id
                self.type = type
                self.function = function
            
            def model_dump(self):
                return {
                    "id": self.id,
                    "type": self.type,
                    "function": self.function.model_dump()
                }

        class Function:
            def __init__(self, name, arguments):
                self.name = name
                self.arguments = arguments
            
            def model_dump(self):
                return {
                    "name": self.name,
                    "arguments": self.arguments
                }

        try:
            chunk_count = 0
            for chunk in response_stream:
                chunk_count += 1
                if not chunk.choices:
                    continue
                    
                delta = chunk.choices[0].delta
                
                # Debug: log what we receive
                has_content = hasattr(delta, 'content') and delta.content
                has_tool_calls = hasattr(delta, 'tool_calls') and delta.tool_calls
                # if chunk_count <= 3 or has_content or has_tool_calls:
                #     from fin_agent.utils import debug_print
                #     debug_print(f"[Stream] Chunk #{chunk_count}: has_content={has_content}, has_tool_calls={has_tool_calls}", file=sys.stderr)
                
                # Handle Content
                if delta.content:
                    content_chunk = delta.content
                    
                    # Detect if API is sending full accumulated content vs incremental deltas
                    if is_incremental is None:
                        # First chunk - determine if incremental or full content
                        if last_content_length == 0:
                            # First chunk - store it
                            collected_content.append(content_chunk)
                            accumulated_content = content_chunk
                            last_content_length = len(content_chunk)
                            yield {"type": "content", "content": content_chunk}
                        else:
                            # Compare with previous accumulated content to determine API behavior
                            if content_chunk.startswith(accumulated_content):
                                # API is sending full accumulated content
                                incremental_part = content_chunk[len(accumulated_content):]
                                if incremental_part:
                                    collected_content.append(incremental_part)
                                    yield {"type": "content", "content": incremental_part}
                                is_incremental = False
                            else:
                                # API is sending incremental content
                                collected_content.append(content_chunk)
                                accumulated_content += content_chunk
                                last_content_length = len(accumulated_content)
                                yield {"type": "content", "content": content_chunk}
                                is_incremental = True
                    else:
                        if is_incremental:
                            # Normal incremental API behavior
                            collected_content.append(content_chunk)
                            accumulated_content += content_chunk
                            last_content_length = len(accumulated_content)
                            yield {"type": "content", "content": content_chunk}
                        else:
                            # Full content API behavior - extract only new incremental part
                            if content_chunk.startswith(accumulated_content):
                                incremental_part = content_chunk[len(accumulated_content):]
                                if incremental_part:
                                    collected_content.append(incremental_part)
                                    yield {"type": "content", "content": incremental_part}
                            else:
                                # Fallback: treat as incremental if not matching expected pattern
                                collected_content.append(content_chunk)
                                accumulated_content += content_chunk
                                last_content_length = len(accumulated_content)
                                yield {"type": "content", "content": content_chunk}
                            
                            # Update accumulated content
                            accumulated_content = content_chunk
                            last_content_length = len(content_chunk)
                    
                    # Debug: Log content chunks to detect duplicates
                    if chunk_count <= 50:
                        from fin_agent.utils import debug_print
                        incremental_len = len(incremental_part) if 'incremental_part' in locals() else 'N/A'
                        debug_print(f"[Stream #{chunk_count}] is_incremental={is_incremental}, chunk_len={len(content_chunk)}, incremental_len={incremental_len}, content: {repr(content_chunk[:50])}", file=sys.stderr)
                
                # Handle Tool Calls (streaming)
                if delta.tool_calls:
                    for tc in delta.tool_calls:
                        index = tc.index
                        
                        # Yield a tool_call_chunk to allow real-time display
                        yield {
                            "type": "tool_call_chunk",
                            "index": index,
                            "id": tc.id if tc.id else None,
                            "name": tc.function.name if tc.function and tc.function.name else None,
                            "arguments": tc.function.arguments if tc.function and tc.function.arguments else None
                        }

                        if index not in collected_tool_calls:
                            collected_tool_calls[index] = {
                                "id": "", "type": "function", "name": "", "arguments": ""
                            }
                        
                        if tc.id:
                            collected_tool_calls[index]["id"] += tc.id
                        if tc.function:
                            if tc.function.name:
                                collected_tool_calls[index]["name"] += tc.function.name
                            if tc.function.arguments:
                                collected_tool_calls[index]["arguments"] += tc.function.arguments

            # Construct final message
            final_content = "".join(collected_content) if collected_content else None
            
            final_tool_calls = []
            if collected_tool_calls:
                # Sort by index to ensure order
                sorted_indices = sorted(collected_tool_calls.keys())
                for index in sorted_indices:
                    tc_data = collected_tool_calls[index]
                    final_tool_calls.append(
                        ToolCall(
                            id=tc_data["id"],
                            type="function",
                            function=Function(
                                name=tc_data["name"],
                                arguments=tc_data["arguments"]
                            )
                        )
                    )
            
            final_message = Message(
                role="assistant",
                content=final_content,
                tool_calls=final_tool_calls if final_tool_calls else None
            )
            
            # Yield the final message object
            yield {"type": "response", "response": final_message}

        except Exception as e:
            import traceback
            from fin_agent.utils import debug_print
            debug_print(f"Exception in _handle_stream: {traceback.format_exc()}", file=sys.stderr)
            raise e
