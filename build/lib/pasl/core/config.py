import os
import json
from pathlib import Path
from typing import Optional, Tuple, Type
from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings, 
    SettingsConfigDict, 
    PydanticBaseSettingsSource,
    JsonConfigSettingsSource
)

class Config(BaseSettings):
    """PASL Configuration Model"""
    model_config = SettingsConfigDict(
        env_prefix="PASL_", 
        case_sensitive=False
    )

    home_dir: str = Field(default_factory=lambda: str(Path.home() / ".personal-ai"))
    port: int = 1567
    log_level: str = "INFO"
    
    sqlite_path: Optional[str] = None
    lancedb_path: Optional[str] = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: Type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> Tuple[PydanticBaseSettingsSource, ...]:
        # We will define the source priority here.
        # Priority: Init > Env > File (if provided) > Defaults
        # But in our case, we want Env > File > Defaults.
        # We'll handle the file loading in the Manager.
        return (init_settings, env_settings, dotenv_settings)

class ConfigManager:
    """Handles loading and managing PASL configuration"""
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = Path(config_path) if config_path else Path.home() / ".personal-ai" / "config" / "config.json"

    def load(self) -> Config:
        """
        Loads configuration with the following priority:
        1. Environment Variables
        2. Config File
        3. Default values
        """
        # 1. Load file data if it exists
        file_data = {}
        if self.config_path.exists():
            try:
                with open(self.config_path, "r") as f:
                    file_data = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                raise RuntimeError(f"Failed to load config file: {e}")

        # 2. Create Config object. 
        # To ensure Env > File, we can't pass file_data as kwargs to Config() 
        # because kwargs (init_settings) have highest priority.
        # Instead, we can load file_data into the environment or use a custom source.
        # The simplest way without complex custom sources is to manually 
        # merge them, but then we lose Pydantic's automatic env loading.
        
        # Correct Pydantic v2 way: use a custom source for the JSON file.
        # For simplicity in this step, we'll implement a manual merge that respects priority.
        
        # a. Get defaults from Config()
        # b. Update with file_data
        # c. Update with env vars
        
        # Actually, BaseSettings handles Env and Defaults. 
        # We just need to inject the file data *below* the env vars.
        
        # Let's use the approach:
        # Load defaults + env -> config_obj
        # If file exists, create a config_obj that considers file data as a base.
        
        # Let's try this: 
        # Pass file_data to a separate Pydantic model, then use that to populate.
        # Or more simply: manually check env vars for the fields we care about.
        
        # Wait, if I use `Config(**file_data)`, and then manually override with env vars:
        config = Config(**file_data)
        
        # Manually override with env vars for each field to ensure Env > File
        for field_name in Config.model_fields:
            env_var = f"PASL_{field_name.upper()}"
            env_val = os.environ.get(env_var)
            if env_val is not None:
                # Cast to the correct type based on the field
                field_type = Config.model_fields[field_name].annotation
                try:
                    if field_type == int:
                        setattr(config, field_name, int(env_val))
                    elif field_type == bool:
                        setattr(config, field_name, env_val.lower() in ("true", "1", "yes"))
                    else:
                        setattr(config, field_name, env_val)
                except ValueError:
                    pass # Or handle error
                    
        return config
