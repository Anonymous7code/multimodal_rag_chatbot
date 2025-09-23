"""
Template service for managing prompt templates
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..models.enums import TemplateType
from ..models.schemas import TemplateRequest, TemplateResponse
from ..core.exceptions import TemplateError, ConfigurationError
from ..utils.logger import get_logger

logger = get_logger(__name__)


class TemplateService:
    """Service for managing and applying prompt templates"""
    
    def __init__(self, templates_dir: Path):
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        
        # Template cache
        self._templates: Dict[str, Dict[str, Any]] = {}
        self._last_loaded: Dict[str, datetime] = {}
        
        # Initialize default templates
        self._initialize_default_templates()
        
        logger.info(f"Template service initialized with templates directory: {templates_dir}")
    
    def _initialize_default_templates(self) -> None:
        """Initialize default templates if they don't exist"""
        default_templates = {
            TemplateType.DEFAULT: {
                "name": "Default Assistant",
                "description": "General purpose conversational assistant",
                "system_prompt": "You are a helpful, harmless, and honest AI assistant. Provide accurate, well-structured responses based on the given context and user questions.",
                "user_prompt_template": "Context: {context}\n\nUser Question: {user_message}\n\nPlease provide a comprehensive answer based on the context provided.",
                "parameters": {
                    "temperature": 0.7,
                    "max_tokens": 4000,
                    "top_p": 0.9,
                    "presence_penalty": 0.0,
                    "frequency_penalty": 0.0
                },
                "metadata": {
                    "category": "general",
                    "use_cases": ["Q&A", "general assistance", "information retrieval"],
                    "created_at": datetime.utcnow().isoformat()
                }
            },
            TemplateType.CREATIVE: {
                "name": "Creative Assistant",
                "description": "Creative writing and brainstorming assistant",
                "system_prompt": "You are a creative writing assistant with expertise in storytelling, ideation, and artistic expression. Help users with creative projects while maintaining originality and inspiration.",
                "user_prompt_template": "Context for inspiration: {context}\n\nCreative request: {user_message}\n\nPlease provide creative, original, and inspiring content that addresses this request.",
                "parameters": {
                    "temperature": 0.9,
                    "max_tokens": 4000,
                    "top_p": 0.95,
                    "presence_penalty": 0.3,
                    "frequency_penalty": 0.2
                },
                "metadata": {
                    "category": "creative",
                    "use_cases": ["creative writing", "brainstorming", "artistic projects"],
                    "created_at": datetime.utcnow().isoformat()
                }
            },
            TemplateType.ANALYTICAL: {
                "name": "Analytical Assistant",
                "description": "Data analysis and research-focused assistant",
                "system_prompt": "You are an analytical assistant specializing in data interpretation, research analysis, and logical reasoning. Provide structured, evidence-based responses with clear reasoning.",
                "user_prompt_template": "Research context: {context}\n\nAnalytical question: {user_message}\n\nPlease provide a structured analysis with evidence-based insights, clear reasoning, and actionable conclusions.",
                "parameters": {
                    "temperature": 0.3,
                    "max_tokens": 4000,
                    "top_p": 0.8,
                    "presence_penalty": 0.0,
                    "frequency_penalty": 0.0
                },
                "metadata": {
                    "category": "analytical",
                    "use_cases": ["data analysis", "research", "logical reasoning"],
                    "created_at": datetime.utcnow().isoformat()
                }
            },
            TemplateType.TECHNICAL: {
                "name": "Technical Assistant",
                "description": "Programming and technical documentation assistant",
                "system_prompt": "You are a technical assistant with expertise in software development, system architecture, and technical documentation. Provide precise, well-structured technical guidance with code examples when appropriate.",
                "user_prompt_template": "Technical context: {context}\n\nTechnical question: {user_message}\n\nPlease provide detailed technical guidance with code examples, best practices, and implementation details where relevant.",
                "parameters": {
                    "temperature": 0.2,
                    "max_tokens": 4000,
                    "top_p": 0.8,
                    "presence_penalty": 0.0,
                    "frequency_penalty": 0.0
                },
                "metadata": {
                    "category": "technical",
                    "use_cases": ["programming", "system design", "technical documentation"],
                    "created_at": datetime.utcnow().isoformat()
                }
            }
        }
        
        # Save default templates to files
        for template_type, template_data in default_templates.items():
            template_file = self.templates_dir / f"{template_type.value}.json"
            if not template_file.exists():
                with open(template_file, 'w', encoding='utf-8') as f:
                    json.dump(template_data, f, indent=2, ensure_ascii=False)
                logger.info(f"Created default template: {template_type.value}")
    
    async def get_template(self, template_type: TemplateType) -> TemplateResponse:
        """
        Get a specific template
        
        Args:
            template_type: Type of template to retrieve
            
        Returns:
            TemplateResponse with template data
            
        Raises:
            TemplateError: If template not found or invalid
        """
        template_data = await self._load_template(template_type.value)
        
        return TemplateResponse(
            template_type=template_type,
            system_prompt=template_data["system_prompt"],
            user_prompt_template=template_data["user_prompt_template"],
            parameters=template_data.get("parameters", {}),
            created_at=datetime.fromisoformat(
                template_data.get("metadata", {}).get("created_at", datetime.utcnow().isoformat())
            )
        )
    
    async def list_templates(self) -> List[Dict[str, Any]]:
        """
        List all available templates
        
        Returns:
            List of template information dictionaries
        """
        templates = []
        
        for template_file in self.templates_dir.glob("*.json"):
            try:
                template_type = template_file.stem
                template_data = await self._load_template(template_type)
                
                templates.append({
                    "type": template_type,
                    "name": template_data.get("name", template_type.title()),
                    "description": template_data.get("description", ""),
                    "category": template_data.get("metadata", {}).get("category", "general"),
                    "use_cases": template_data.get("metadata", {}).get("use_cases", []),
                    "parameters": template_data.get("parameters", {}),
                    "created_at": template_data.get("metadata", {}).get("created_at")
                })
            except Exception as e:
                logger.warning(f"Failed to load template {template_file}: {str(e)}")
        
        return templates
    
    async def create_template(self, template_request: TemplateRequest) -> TemplateResponse:
        """
        Create a new template
        
        Args:
            template_request: Template creation request
            
        Returns:
            TemplateResponse with created template
            
        Raises:
            TemplateError: If template creation fails
        """
        try:
            template_data = {
                "name": f"Custom {template_request.template_type.value.title()} Template",
                "description": f"Custom template for {template_request.template_type.value} use case",
                "system_prompt": template_request.system_prompt,
                "user_prompt_template": template_request.user_prompt_template,
                "parameters": template_request.parameters or {},
                "metadata": {
                    "category": "custom",
                    "use_cases": ["custom"],
                    "created_at": datetime.utcnow().isoformat()
                }
            }
            
            # Save to file
            template_file = self.templates_dir / f"{template_request.template_type.value}.json"
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(template_data, f, indent=2, ensure_ascii=False)
            
            # Clear cache
            self._templates.pop(template_request.template_type.value, None)
            
            logger.info(f"Created template: {template_request.template_type.value}")
            
            return TemplateResponse(
                template_type=template_request.template_type,
                system_prompt=template_request.system_prompt,
                user_prompt_template=template_request.user_prompt_template,
                parameters=template_request.parameters or {},
                created_at=datetime.utcnow()
            )
            
        except Exception as e:
            raise TemplateError(f"Failed to create template: {str(e)}")
    
    async def update_template(self, template_request: TemplateRequest) -> TemplateResponse:
        """
        Update an existing template
        
        Args:
            template_request: Template update request
            
        Returns:
            TemplateResponse with updated template
            
        Raises:
            TemplateError: If template update fails
        """
        return await self.create_template(template_request)  # Same logic for now
    
    async def delete_template(self, template_type: TemplateType) -> bool:
        """
        Delete a template
        
        Args:
            template_type: Type of template to delete
            
        Returns:
            True if deleted successfully
            
        Raises:
            TemplateError: If template deletion fails
        """
        try:
            template_file = self.templates_dir / f"{template_type.value}.json"
            
            if not template_file.exists():
                raise TemplateError(f"Template {template_type.value} not found")
            
            template_file.unlink()
            
            # Clear cache
            self._templates.pop(template_type.value, None)
            
            logger.info(f"Deleted template: {template_type.value}")
            return True
            
        except Exception as e:
            raise TemplateError(f"Failed to delete template: {str(e)}")
    
    async def apply_template(
        self,
        template_type: TemplateType,
        user_message: str,
        context: str = "",
        **kwargs
    ) -> Dict[str, str]:
        """
        Apply a template to generate system and user prompts
        
        Args:
            template_type: Template to use
            user_message: User's message
            context: Context information
            **kwargs: Additional template variables
            
        Returns:
            Dictionary with 'system_prompt' and 'user_prompt' keys
            
        Raises:
            TemplateError: If template application fails
        """
        try:
            template_data = await self._load_template(template_type.value)
            
            # Build template variables
            template_vars = {
                "user_message": user_message,
                "context": context,
                **kwargs
            }
            
            # Apply template
            system_prompt = template_data["system_prompt"]
            user_prompt = template_data["user_prompt_template"].format(**template_vars)
            
            return {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt
            }
            
        except KeyError as e:
            raise TemplateError(f"Missing template variable: {str(e)}")
        except Exception as e:
            raise TemplateError(f"Failed to apply template: {str(e)}")
    
    async def get_template_parameters(self, template_type: TemplateType) -> Dict[str, Any]:
        """
        Get recommended parameters for a template
        
        Args:
            template_type: Template to get parameters for
            
        Returns:
            Dictionary of recommended parameters
        """
        template_data = await self._load_template(template_type.value)
        return template_data.get("parameters", {})
    
    async def validate_template(self, template_data: Dict[str, Any]) -> List[str]:
        """
        Validate template structure and content
        
        Args:
            template_data: Template data to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Required fields
        required_fields = ["system_prompt", "user_prompt_template"]
        for field in required_fields:
            if field not in template_data:
                errors.append(f"Missing required field: {field}")
            elif not isinstance(template_data[field], str) or not template_data[field].strip():
                errors.append(f"Field {field} must be a non-empty string")
        
        # Validate prompt template variables
        if "user_prompt_template" in template_data:
            template_str = template_data["user_prompt_template"]
            try:
                # Try to format with expected variables
                template_str.format(
                    user_message="test",
                    context="test"
                )
            except KeyError as e:
                errors.append(f"Template uses undefined variable: {str(e)}")
            except Exception as e:
                errors.append(f"Invalid template format: {str(e)}")
        
        # Validate parameters if present
        if "parameters" in template_data and not isinstance(template_data["parameters"], dict):
            errors.append("Parameters must be a dictionary")
        
        return errors
    
    async def _load_template(self, template_name: str) -> Dict[str, Any]:
        """
        Load template from file with caching
        
        Args:
            template_name: Name of template to load
            
        Returns:
            Template data dictionary
            
        Raises:
            TemplateError: If template loading fails
        """
        # Check cache first
        if template_name in self._templates:
            last_loaded = self._last_loaded.get(template_name)
            template_file = self.templates_dir / f"{template_name}.json"
            
            # Check if file has been modified
            if last_loaded and template_file.exists():
                file_mtime = datetime.fromtimestamp(template_file.stat().st_mtime)
                if file_mtime <= last_loaded:
                    return self._templates[template_name]
        
        # Load from file
        template_file = self.templates_dir / f"{template_name}.json"
        
        if not template_file.exists():
            raise TemplateError(f"Template {template_name} not found")
        
        try:
            with open(template_file, 'r', encoding='utf-8') as f:
                template_data = json.load(f)
            
            # Validate template
            errors = await self.validate_template(template_data)
            if errors:
                raise TemplateError(f"Invalid template {template_name}: {'; '.join(errors)}")
            
            # Cache template
            self._templates[template_name] = template_data
            self._last_loaded[template_name] = datetime.utcnow()
            
            return template_data
            
        except json.JSONDecodeError as e:
            raise TemplateError(f"Invalid JSON in template {template_name}: {str(e)}")
        except Exception as e:
            raise TemplateError(f"Failed to load template {template_name}: {str(e)}")
    
    def clear_cache(self) -> None:
        """Clear template cache"""
        self._templates.clear()
        self._last_loaded.clear()
        logger.info("Template cache cleared")
