"""
Base Agent Class for NexusTrade AI Trading Swarm

This module provides the abstract base class for all AI agents
using the Kimi API (Moonshot AI) for decision making.
"""

import os
import json
import asyncio
from abc import ABC, abstractmethod
from typing import Any, Optional
from datetime import datetime

import structlog
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

# Configure structured logging
logger = structlog.get_logger()


class AgentResponse(BaseModel):
    """Base model for agent responses."""
    agent_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    latency_ms: float = 0.0
    raw_response: dict = Field(default_factory=dict)
    error: Optional[str] = None
    
    class Config:
        extra = "allow"


class BaseAgent(ABC):
    """
    Abstract base class for all AI trading agents.
    
    Each agent uses the Kimi API to analyze market data and provide
    structured recommendations for the trading swarm.
    
    Attributes:
        name: Human-readable name of the agent
        weight: Voting weight in consensus mechanism (0-1)
        system_prompt: The agent's personality and instructions
        client: Async OpenAI-compatible client for Kimi API
    """
    
    def __init__(
        self,
        name: str,
        weight: float,
        system_prompt: str,
        api_key: Optional[str] = None,
        base_url: str = "https://api.moonshot.cn/v1",
        model: str = "kimi-k1-5",
        temperature: float = 0.2,
        timeout: int = 30,
    ):
        """
        Initialize the base agent.
        
        Args:
            name: Agent identifier
            weight: Voting weight (0.0 - 1.0)
            system_prompt: System instructions for the AI
            api_key: Kimi API key (defaults to KIMI_API_KEY env var)
            base_url: Kimi API base URL
            model: Model to use (kimi-k1-5)
            temperature: Response randomness (0-1)
            timeout: API timeout in seconds
        """
        self.name = name
        self.weight = weight
        self.system_prompt = system_prompt
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        
        # Initialize Kimi API client
        self._api_key = api_key or os.getenv("KIMI_API_KEY")
        if not self._api_key:
            raise ValueError(
                "Kimi API key not found. Set KIMI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.client = AsyncOpenAI(
            api_key=self._api_key,
            base_url=base_url,
            timeout=timeout,
        )
        
        self._logger = logger.bind(agent=self.name)
    
    @abstractmethod
    def _build_user_prompt(self, market_context: dict) -> str:
        """
        Build the user prompt from market context.
        
        Each agent implementation should override this to format
        the market data in a way specific to their analysis.
        
        Args:
            market_context: Dictionary containing market data
            
        Returns:
            Formatted string prompt for the AI
        """
        pass
    
    @abstractmethod
    def _parse_response(self, response: dict) -> AgentResponse:
        """
        Parse and validate the AI response.
        
        Each agent should override this to validate the response
        matches their expected schema.
        
        Args:
            response: Raw JSON response from Kimi API
            
        Returns:
            Validated AgentResponse subclass
        """
        pass
    
    async def analyze(self, market_context: dict) -> AgentResponse:
        """
        Perform AI analysis on market data.
        
        This method:
        1. Builds the user prompt from market context
        2. Calls Kimi API with system + user prompts
        3. Parses and validates the response
        4. Tracks latency and handles errors
        
        Args:
            market_context: Dictionary containing OHLCV, indicators, etc.
            
        Returns:
            AgentResponse with analysis results
        """
        start_time = datetime.utcnow()
        
        try:
            # Build the prompt
            user_prompt = self._build_user_prompt(market_context)
            
            self._logger.info(
                "calling_kimi_api",
                model=self.model,
                prompt_length=len(user_prompt),
            )
            
            # Call Kimi API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=self.temperature,
            )
            
            # Calculate latency
            latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Extract and parse response
            content = response.choices[0].message.content
            raw_response = json.loads(content)
            
            self._logger.info(
                "kimi_api_success",
                latency_ms=latency_ms,
                tokens_used=response.usage.total_tokens if response.usage else None,
            )
            
            # Parse into agent-specific response model
            agent_response = self._parse_response(raw_response)
            agent_response.agent_name = self.name
            agent_response.latency_ms = latency_ms
            agent_response.raw_response = raw_response
            
            return agent_response
            
        except json.JSONDecodeError as e:
            latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            self._logger.error("json_parse_error", error=str(e))
            return AgentResponse(
                agent_name=self.name,
                latency_ms=latency_ms,
                error=f"Failed to parse JSON response: {e}",
            )
            
        except Exception as e:
            latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            self._logger.error("agent_analysis_error", error=str(e))
            return AgentResponse(
                agent_name=self.name,
                latency_ms=latency_ms,
                error=f"Agent analysis failed: {e}",
            )
    
    async def health_check(self) -> bool:
        """
        Check if the agent can connect to Kimi API.
        
        Returns:
            True if API is reachable and responding
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": "Reply with: OK"},
                ],
                max_tokens=10,
            )
            return "OK" in response.choices[0].message.content
        except Exception as e:
            self._logger.error("health_check_failed", error=str(e))
            return False
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', weight={self.weight})"
