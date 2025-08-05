import pytest
from unittest.mock import patch, MagicMock
import requests
from modules.api.llm.aihorde import AIHordeLLMProvider, AIHordeRequest, AIHordeResponse

class TestAIHordeProvider:
    
    def test_build_prompt_simple(self):
        """Test prompt building from message history"""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
            {"role": "user", "content": "How are you?"}
        ]
        
        prompt = AIHordeLLMProvider._build_prompt(messages)
        expected = "User: Hello\n\nAssistant: Hi there!\n\nUser: How are you?\n\nAssistant:"
        
        assert prompt == expected
    
    def test_build_prompt_with_system(self):
        """Test prompt building with system message"""
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"}
        ]
        
        prompt = AIHordeLLMProvider._build_prompt(messages)
        expected = "System: You are helpful\n\nUser: Hello\n\nAssistant:"
        
        assert prompt == expected
    
    def test_build_params_defaults(self):
        """Test parameter building with defaults"""
        params = AIHordeLLMProvider._build_params(None)
        
        assert params["max_length"] == 256
        assert params["temperature"] == 0.7
        assert params["top_p"] == 0.9
        assert "stop_sequence" in params
    
    def test_build_params_with_settings(self):
        """Test parameter building with custom settings"""
        settings = {
            "max_tokens": 512,
            "temperature": 0.5,
            "aihorde_params": {
                "top_k": 50,
                "custom_param": "value"
            }
        }
        
        params = AIHordeLLMProvider._build_params(settings)
        
        assert params["max_length"] == 512
        assert params["temperature"] == 0.5
        assert params["top_k"] == 50
        assert params["custom_param"] == "value"
    
    @patch('requests.post')
    def test_submit_request_success(self, mock_post):
        """Test successful request submission"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "test-uuid",
            "kudos": 10.5,
            "queue_position": 3
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        request = AIHordeLLMProvider._submit_request(
            "Test prompt", 
            "testuser", 
            "test-model", 
            {}
        )
        
        assert request is not None
        assert request.id == "test-uuid"
        assert request.kudos == 10.5
        assert request.queue_position == 3
        
        # Verify API call
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "test-model" in call_args[1]["json"]["models"]
    
    @patch('requests.post')
    def test_submit_request_failure(self, mock_post):
        """Test request submission failure"""
        mock_post.side_effect = requests.exceptions.RequestException("API Error")
        
        request = AIHordeLLMProvider._submit_request(
            "Test prompt", 
            "testuser", 
            "test-model", 
            {}
        )
        
        assert request is None
    
    @patch('requests.get')
    @patch('time.time')
    @patch('time.sleep')
    def test_poll_for_completion_success(self, mock_sleep, mock_time, mock_get):
        """Test successful polling for completion"""
        # Mock time progression
        mock_time.side_effect = [0, 1, 2, 3]
        
        # Mock status responses
        mock_responses = [
            # First poll - still processing
            MagicMock(json=lambda: {
                "done": False,
                "queue_position": 2
            }),
            # Second poll - completed
            MagicMock(json=lambda: {
                "done": True,
                "kudos": 10.5,
                "generations": [{
                    "text": "Generated response",
                    "model": "test-model",
                    "worker_name": "TestWorker"
                }]
            })
        ]
        
        for r in mock_responses:
            r.raise_for_status = MagicMock()
        
        mock_get.side_effect = mock_responses
        
        response = AIHordeLLMProvider._poll_for_completion("test-id")
        
        assert response is not None
        assert response.text == "Generated response"
        assert response.model == "test-model"
        assert response.worker_name == "TestWorker"
        assert response.kudos_cost == 10.5
    
    @patch('requests.get')
    @patch('time.time')
    def test_poll_for_completion_timeout(self, mock_time, mock_get):
        """Test polling timeout"""
        # Mock time to exceed timeout
        mock_time.side_effect = [0, 150]  # Exceeds 120s timeout
        
        mock_response = MagicMock()
        mock_response.json.return_value = {"done": False}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        
        response = AIHordeLLMProvider._poll_for_completion("test-id")
        
        assert response is None
    
    @patch.object(AIHordeLLMProvider, '_submit_request')
    @patch.object(AIHordeLLMProvider, '_poll_for_completion')
    def test_get_completion_text_success(self, mock_poll, mock_submit):
        """Test complete text generation flow"""
        # Mock successful submission
        mock_submit.return_value = AIHordeRequest(
            id="test-id",
            kudos=10.5
        )
        
        # Mock successful completion
        mock_poll.return_value = AIHordeResponse(
            text="Hello from AI Horde!",
            model="test-model",
            worker_name="TestWorker",
            kudos_cost=10.5
        )
        
        messages = [{"role": "user", "content": "Hello"}]
        result = AIHordeLLMProvider.get_completion_text(
            messages,
            "testuser",
            "test-model",
            {}
        )
        
        assert result == "Hello from AI Horde!"
        mock_submit.assert_called_once()
        mock_poll.assert_called_once_with("test-id")

    @patch.object(AIHordeLLMProvider, '_submit_request')
    def test_get_completion_text_submit_failure(self, mock_submit):
        """Test handling of submission failure"""
        mock_submit.return_value = None
        
        messages = [{"role": "user", "content": "Hello"}]
        result = AIHordeLLMProvider.get_completion_text(
            messages,
            "testuser",
            "test-model",
            {}
        )
        
        assert result == "Error: Failed to submit request to AI Horde"

    @patch.object(AIHordeLLMProvider, '_submit_request')
    @patch.object(AIHordeLLMProvider, '_poll_for_completion')
    def test_get_completion_text_timeout(self, mock_poll, mock_submit):
        """Test handling of polling timeout"""
        mock_submit.return_value = AIHordeRequest(
            id="test-id",
            kudos=10.5
        )
        mock_poll.return_value = None
        
        messages = [{"role": "user", "content": "Hello"}]
        result = AIHordeLLMProvider.get_completion_text(
            messages,
            "testuser",
            "test-model",
            {}
        )
        
        assert result == "Error: Request timed out or failed"