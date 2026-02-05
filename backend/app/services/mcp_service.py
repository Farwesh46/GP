"""
BioNova MCP Service (High-Performance Intelligence Hub)
-------------------------------------------------------
Handles intelligent grounded responses with extreme speed and reliability.
- Optimized for <3s response time via Gemini 1.5 Flash.
- Robust Source Attribution: Grounded vs General.
- Resilience: Automatic fallback to Local Engine if Cloud is busy.
"""
import os
import json
import asyncio
import sys
import google.generativeai as genai
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="google.generativeai")
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# BioNova MCP Server Logic
from mcp_server import search_bionova_papers

# Global configuration to avoid repeated setup
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    sys.stderr.write(f"[Service] Configuring Gemini with key: {api_key[:10]}...\n")
    genai.configure(api_key=api_key)
else:
    sys.stderr.write("[Service] WARNING: No GEMINI_API_KEY found in environment.\n")

class MCPService:
    @staticmethod
    async def get_grounded_response(user_message: str) -> Dict[str, Any]:
        """
        Main entry point for Chatbot requests.
        Orchestrates search, reasoning, and source attribution.
        """
        # 1. Smart Intent Detection
        search_triggers = ["research", "paper", "study", "studies", "pubmed", "pmid", "find", "latest", "clinical trial", "evidence"]
        needs_search = any(kw in user_message.lower() for kw in search_triggers)
        
        referenced_papers = []
        context_data = ""
        
        # 2. Fast Search Execution (if needed)
        if needs_search:
            search_query = user_message
            if "?" in user_message: search_query = user_message.split("?")[0]
            for filler in ["what are", "the latest", "tell me about", "research on", "find me", "find", "papers about", "latest research on", "give me"]:
                search_query = search_query.lower().replace(filler, "")
            search_query = search_query.strip() or user_message 

            try:
                sys.stderr.write(f"[Service] Searching BioNova for: '{search_query}'\n")
                results_json = await asyncio.wait_for(search_bionova_papers(search_query, max_results=3), timeout=10.0)
                
                if results_json and "[" in results_json:
                    data = json.loads(results_json)
                    if isinstance(data, list) and len(data) > 0:
                        referenced_papers = [{
                                    "pmid": p.get("pmid"),
                                    "title": p.get("title"),
                                    "journal": p.get("journal", "PubMed")
                                } for p in data]
                        context_data = f"\nVERIFIED RESEARCH PAPERS:\n{results_json}"
            except asyncio.TimeoutError:
                sys.stderr.write(f"[Service] Search timeout after 10s\n")
            except Exception as e:
                sys.stderr.write(f"[Service] Search failed: {e}\n")

        # 3. Dynamic Prompt Construction (Relaxed for versatility)
        if referenced_papers:
            source_label = "BioNova Grounded Intelligence"
            instruction = (
                "You are BioNova AI, an advanced research assistant. "
                "Use the provided papers to answer the user's query accurately. "
                "If the query is outside medicine, still provide the best help possible using the context."
            )
        else:
            source_label = "Google Gemini Intelligence"
            instruction = (
                "You are BioNova AI. Answer the user's query professionally. "
                "While your expertise is biomedical, you are helpful for all topics. "
                "Be concise and clear."
            )

        final_prompt = f"{instruction}\n\nCONTEXT: {context_data if context_data else 'General knowledge mode.'}\n\nQUERY: {user_message}\n\nANSWER:"

        # 4. Fast Cloud Generation with Retry (Improved Pool)
        gemini_quota_exhausted = False
        gemini_worked = False
        
        if api_key:
            # Optimized pool (removed invalid 404 models)
            model_pool = [
                "gemini-flash-latest",
                "gemini-2.0-flash", 
                "gemini-2.0-flash-lite",
                "gemini-1.5-flash"
            ]
            quota_count = 0
            
            for model_name in model_pool:
                try:
                    # Clean up model name for safety
                    full_model_name = model_name if model_name.startswith("models/") else f"models/{model_name}"
                    model = genai.GenerativeModel(full_model_name)
                    
                    response = await asyncio.wait_for(
                        asyncio.to_thread(model.generate_content, final_prompt), 
                        timeout=10.0
                    )
                    if response and hasattr(response, 'text') and response.text:
                        return {
                            "reply": response.text,
                            "success": True,
                            "source": source_label,
                            "papers": referenced_papers
                        }
                except Exception as e:
                    error_str = str(e)
                    if "429" in error_str or "quota" in error_str.lower():
                        sys.stderr.write(f"[Service] {model_name} quota exceeded\n")
                        quota_count += 1
                        continue
                    # Only log non-quota errors if verbose
                    sys.stderr.write(f"[Service] {model_name} failed: {error_str[:30]}...\n")
                    continue
            
            if quota_count >= 2: # If multiple models hit quota, mark as quota issue
                gemini_quota_exhausted = True

        # 5. Local Engine Fallback with Robust Retry
        if not gemini_worked:
            try:
                import httpx
                from app.config import get_settings
                settings = get_settings()
                
                # Use a single, longer attempt for local to avoid thrashing
                # Increased to 90s to ensure even slow machines can generate a response
                async with httpx.AsyncClient(timeout=90.0, trust_env=False) as client:
                    ollama_res = await client.post(
                        f"{settings.OLLAMA_BASE_URL}/api/generate",
                        json={
                            "model": settings.OLLAMA_MODEL,
                            "prompt": final_prompt,
                            "stream": False
                        }
                    )
                    if ollama_res.status_code == 200:
                        local_reply = ollama_res.json().get("response", "")
                        if local_reply and len(local_reply.strip()) > 5:
                            return {
                                "reply": local_reply,
                                "success": True,
                                "source": f"BioNova Local Engine ({'Grounded' if referenced_papers else 'General Knowledge'})",
                                "papers": referenced_papers
                            }
            except Exception as ollama_err:
                sys.stderr.write(f"[Service] Local Engine failed: {str(ollama_err)[:50]}\n")

        # 6. Emergency Fallback
        if gemini_quota_exhausted:
            return {
                "reply": "⚠️ Your Gemini API quota has been exhausted and the local AI engine is currently unavailable. Please:\n\n1. Ensure Ollama is running: Open a terminal and run 'ollama serve'\n2. Wait 24 hours for your Gemini quota to reset\n3. Or upgrade your Gemini plan at https://ai.google.dev/\n\nThe system will automatically recover once either service is available.",
                "success": False,
                "source": "API Quota Exhausted"
            }
        
        return {
            "reply": "I'm experiencing connectivity issues with both Cloud and Local AI engines. Please:\n\n1. Ensure Ollama is running: Open a terminal and run 'ollama serve'\n2. Check your internet connection\n3. Try again in a few moments\n\nIf the issue persists, please contact support.",
            "success": False,
            "source": "System Unavailable"
        }
