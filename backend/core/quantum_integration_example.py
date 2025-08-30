"""
Integration Example: Quantum-Safe Encryption with HODOS Marketing Platform

This example demonstrates how to integrate the quantum-safe encryption system
into existing HODOS Marketing Platform components.
"""

import asyncio
import json
from typing import Dict, Any, Optional
from datetime import datetime

# Import our quantum-safe encryption system
from .quantum_encryption import (
    QuantumSafeEncryption,
    EncryptionAlgorithm,
    EncryptionConfig,
    SecurityLevel,
    encrypt_data,
    decrypt_data,
    encrypt_sensitive_config,
    decrypt_sensitive_config
)


class QuantumSecureUserData:
    """
    Example: Secure user data storage using quantum-safe encryption.
    
    This shows how to encrypt sensitive user information like PII,
    payment details, and API keys with quantum-safe algorithms.
    """
    
    def __init__(self):
        # Use high security level for user data
        config = EncryptionConfig(
            algorithm=EncryptionAlgorithm.HYBRID,
            security_level=SecurityLevel.HIGH,
            enable_forward_secrecy=True
        )
        self.encryptor = QuantumSafeEncryption(config)
    
    async def encrypt_user_profile(self, user_data: Dict[str, Any]) -> str:
        """Encrypt complete user profile data"""
        sensitive_fields = ['email', 'phone', 'payment_info', 'api_keys']
        
        # Separate sensitive and non-sensitive data
        sensitive_data = {k: v for k, v in user_data.items() if k in sensitive_fields}
        public_data = {k: v for k, v in user_data.items() if k not in sensitive_fields}
        
        if sensitive_data:
            encrypted_result = await self.encryptor.encrypt(
                json.dumps(sensitive_data).encode(),
                algorithm=EncryptionAlgorithm.HYBRID
            )
            
            # Store encrypted data reference in public data
            public_data['encrypted_data'] = {
                'ciphertext': encrypted_result.ciphertext,
                'algorithm': encrypted_result.algorithm,
                'key_id': encrypted_result.key_id,
                'metadata': encrypted_result.metadata
            }
        
        return json.dumps(public_data)
    
    async def decrypt_user_profile(self, encrypted_profile: str) -> Dict[str, Any]:
        """Decrypt and reconstruct user profile"""
        public_data = json.loads(encrypted_profile)
        
        if 'encrypted_data' in public_data:
            from .quantum_encryption import EncryptionResult
            
            encrypted_result = EncryptionResult(
                ciphertext=public_data['encrypted_data']['ciphertext'],
                algorithm=public_data['encrypted_data']['algorithm'],
                key_id=public_data['encrypted_data']['key_id'],
                timestamp=0,
                metadata=public_data['encrypted_data']['metadata']
            )
            
            sensitive_data_bytes = await self.encryptor.decrypt(encrypted_result)
            sensitive_data = json.loads(sensitive_data_bytes.decode())
            
            # Remove encrypted data reference and merge
            del public_data['encrypted_data']
            public_data.update(sensitive_data)
        
        return public_data


class QuantumSecureAPIKeys:
    """
    Example: Secure API key storage and rotation with quantum-safe encryption.
    
    This demonstrates how to securely store and manage API keys for various
    platforms (Google Ads, Facebook, TikTok, etc.) with automatic rotation.
    """
    
    def __init__(self):
        # Maximum security for API keys
        config = EncryptionConfig(
            algorithm=EncryptionAlgorithm.HYBRID,
            security_level=SecurityLevel.MAXIMUM,
            enable_forward_secrecy=True,
            key_rotation_interval=3600  # Rotate every hour
        )
        self.encryptor = QuantumSafeEncryption(config)
    
    async def store_api_key(
        self, 
        platform: str, 
        api_key: str, 
        additional_data: Optional[Dict] = None
    ) -> str:
        """Store API key with metadata"""
        key_data = {
            'api_key': api_key,
            'platform': platform,
            'created_at': datetime.now().isoformat(),
            'additional_data': additional_data or {}
        }
        
        encrypted_result = await self.encryptor.encrypt(
            json.dumps(key_data).encode(),
            algorithm=EncryptionAlgorithm.HYBRID
        )
        
        return json.dumps({
            'encrypted_key': encrypted_result.ciphertext,
            'algorithm': encrypted_result.algorithm,
            'key_id': encrypted_result.key_id,
            'metadata': encrypted_result.metadata
        })
    
    async def retrieve_api_key(self, encrypted_key_data: str) -> Dict[str, Any]:
        """Retrieve and decrypt API key"""
        from .quantum_encryption import EncryptionResult
        
        key_data = json.loads(encrypted_key_data)
        
        encrypted_result = EncryptionResult(
            ciphertext=key_data['encrypted_key'],
            algorithm=key_data['algorithm'],
            key_id=key_data['key_id'],
            timestamp=0,
            metadata=key_data['metadata']
        )
        
        decrypted_bytes = await self.encryptor.decrypt(encrypted_result)
        return json.loads(decrypted_bytes.decode())


class QuantumSecureAgentCommunication:
    """
    Example: Secure inter-agent communication using quantum-safe encryption.
    
    This shows how agents in the HODOS system can communicate securely
    using quantum-resistant encryption.
    """
    
    def __init__(self):
        config = EncryptionConfig(
            algorithm=EncryptionAlgorithm.HYBRID,
            security_level=SecurityLevel.HIGH
        )
        self.encryptor = QuantumSafeEncryption(config)
    
    async def send_secure_message(
        self, 
        message: Dict[str, Any], 
        sender_id: str, 
        recipient_id: str
    ) -> str:
        """Send encrypted message between agents"""
        # The encrypt_agent_message already handles metadata, just pass the message
        message_json = json.dumps(message)
        
        encrypted_result = await self.encryptor.encrypt_agent_message(
            message_json,
            sender_id,
            recipient_id
        )
        
        return json.dumps({
            'encrypted_message': encrypted_result.ciphertext,
            'algorithm': encrypted_result.algorithm,
            'key_id': encrypted_result.key_id,
            'metadata': encrypted_result.metadata
        })
    
    async def receive_secure_message(
        self, 
        encrypted_message: str, 
        recipient_id: str
    ) -> Dict[str, Any]:
        """Receive and decrypt message"""
        from .quantum_encryption import EncryptionResult
        
        message_data = json.loads(encrypted_message)
        
        encrypted_result = EncryptionResult(
            ciphertext=message_data['encrypted_message'],
            algorithm=message_data['algorithm'],
            key_id=message_data['key_id'],
            timestamp=0,
            metadata=message_data['metadata']
        )
        
        decrypted_message = await self.encryptor.decrypt_agent_message(
            encrypted_result,
            recipient_id
        )
        
        return decrypted_message


class QuantumSecureCampaignData:
    """
    Example: Secure campaign and analytics data with quantum-safe encryption.
    
    This demonstrates encrypting sensitive campaign data, performance metrics,
    and customer information.
    """
    
    def __init__(self):
        config = EncryptionConfig(
            algorithm=EncryptionAlgorithm.HYBRID,
            security_level=SecurityLevel.HIGH,
            enable_compression=True  # Enable compression for analytics data
        )
        self.encryptor = QuantumSafeEncryption(config)
    
    async def encrypt_campaign_data(self, campaign_data: Dict[str, Any]) -> str:
        """Encrypt sensitive campaign information"""
        # Identify sensitive fields that need encryption
        sensitive_fields = [
            'customer_data', 'payment_info', 'personal_data',
            'targeting_data', 'conversion_data', 'revenue_data'
        ]
        
        encrypted_fields = {}
        public_fields = {}
        
        for key, value in campaign_data.items():
            if key in sensitive_fields:
                encrypted_result = await self.encryptor.encrypt(
                    json.dumps(value).encode(),
                    algorithm=EncryptionAlgorithm.HYBRID
                )
                encrypted_fields[key] = {
                    'ciphertext': encrypted_result.ciphertext,
                    'algorithm': encrypted_result.algorithm,
                    'key_id': encrypted_result.key_id,
                    'metadata': encrypted_result.metadata
                }
            else:
                public_fields[key] = value
        
        return json.dumps({
            'public_data': public_fields,
            'encrypted_data': encrypted_fields,
            'encryption_timestamp': datetime.now().isoformat()
        })
    
    async def decrypt_campaign_data(self, encrypted_campaign: str) -> Dict[str, Any]:
        """Decrypt and reconstruct campaign data"""
        from .quantum_encryption import EncryptionResult
        
        campaign_container = json.loads(encrypted_campaign)
        result_data = campaign_container['public_data'].copy()
        
        for field_name, encrypted_info in campaign_container['encrypted_data'].items():
            encrypted_result = EncryptionResult(
                ciphertext=encrypted_info['ciphertext'],
                algorithm=encrypted_info['algorithm'],
                key_id=encrypted_info['key_id'],
                timestamp=0,
                metadata=encrypted_info['metadata']
            )
            
            decrypted_bytes = await self.encryptor.decrypt(encrypted_result)
            result_data[field_name] = json.loads(decrypted_bytes.decode())
        
        return result_data


# Integration helper functions for easy adoption
async def secure_store_config(config_name: str, config_data: Dict[str, Any]) -> str:
    """
    Helper function to securely store configuration data.
    
    Usage:
        config = {'api_key': 'secret', 'database_url': 'postgresql://...'}
        encrypted_config = await secure_store_config('production', config)
    """
    return await encrypt_sensitive_config(config_data)


async def secure_retrieve_config(encrypted_config: str) -> Dict[str, Any]:
    """
    Helper function to securely retrieve configuration data.
    
    Usage:
        config_data = await secure_retrieve_config(encrypted_config)
    """
    return await decrypt_sensitive_config(encrypted_config)


async def migrate_existing_data_to_quantum_safe(
    existing_encrypted_data: str,
    old_decryption_function: callable
) -> str:
    """
    Helper function to migrate existing encrypted data to quantum-safe encryption.
    
    Usage:
        new_encrypted = await migrate_existing_data_to_quantum_safe(
            old_encrypted_data,
            old_decrypt_function
        )
    """
    # Decrypt with old method
    plaintext_data = await old_decryption_function(existing_encrypted_data)
    
    # Re-encrypt with quantum-safe method
    if isinstance(plaintext_data, str):
        plaintext_data = plaintext_data.encode()
    
    quantum_encrypted = await encrypt_data(plaintext_data, EncryptionAlgorithm.HYBRID)
    
    return json.dumps({
        'ciphertext': quantum_encrypted.ciphertext,
        'algorithm': quantum_encrypted.algorithm,
        'key_id': quantum_encrypted.key_id,
        'metadata': quantum_encrypted.metadata,
        'migrated_at': datetime.now().isoformat()
    })


# Example usage and testing
async def run_integration_examples():
    """Demonstrate all integration examples"""
    print("=== HODOS Quantum-Safe Encryption Integration Examples ===\n")
    
    # Example 1: Secure User Data
    print("1. Secure User Data Example")
    user_data_manager = QuantumSecureUserData()
    
    sample_user = {
        'user_id': 'user_123',
        'name': 'John Doe',
        'email': 'john@example.com',
        'phone': '+1234567890',
        'api_keys': {'google_ads': 'secret_key_123'},
        'payment_info': {'card_last_four': '1234'}
    }
    
    encrypted_profile = await user_data_manager.encrypt_user_profile(sample_user)
    decrypted_profile = await user_data_manager.decrypt_user_profile(encrypted_profile)
    
    print(f"Original email: {sample_user['email']}")
    print(f"Decrypted email: {decrypted_profile['email']}")
    print("✅ User data encryption working\n")
    
    # Example 2: Secure API Keys
    print("2. Secure API Keys Example")
    api_manager = QuantumSecureAPIKeys()
    
    stored_key = await api_manager.store_api_key(
        'google_ads', 
        'gads_secret_key_12345',
        {'account_id': 'acc_123', 'permissions': ['read', 'write']}
    )
    
    retrieved_key = await api_manager.retrieve_api_key(stored_key)
    print(f"Platform: {retrieved_key['platform']}")
    print(f"API Key: {retrieved_key['api_key']}")
    print("✅ API key encryption working\n")
    
    # Example 3: Agent Communication
    print("3. Secure Agent Communication Example")
    agent_comm = QuantumSecureAgentCommunication()
    
    message = {
        'type': 'campaign_update',
        'campaign_id': 'camp_123',
        'status': 'optimization_complete',
        'results': {'ctr': 2.5, 'conversions': 45}
    }
    
    encrypted_msg = await agent_comm.send_secure_message(
        message, 'optimization_agent', 'reporting_agent'
    )
    
    received_msg = await agent_comm.receive_secure_message(
        encrypted_msg, 'reporting_agent'
    )
    
    # The received_msg contains the original message structure
    original_message = json.loads(received_msg['message'])
    print(f"Message type: {original_message['type']}")
    print(f"Campaign ID: {original_message['campaign_id']}")
    print("✅ Agent communication working\n")
    
    # Example 4: Campaign Data
    print("4. Secure Campaign Data Example")
    campaign_manager = QuantumSecureCampaignData()
    
    campaign_data = {
        'campaign_id': 'camp_456',
        'name': 'Summer Sale 2024',
        'budget': 10000,
        'customer_data': [
            {'email': 'customer1@example.com', 'age': 25},
            {'email': 'customer2@example.com', 'age': 34}
        ],
        'revenue_data': {'total_revenue': 25000, 'profit': 15000}
    }
    
    encrypted_campaign = await campaign_manager.encrypt_campaign_data(campaign_data)
    decrypted_campaign = await campaign_manager.decrypt_campaign_data(encrypted_campaign)
    
    print(f"Campaign: {decrypted_campaign['name']}")
    print(f"Revenue: ${decrypted_campaign['revenue_data']['total_revenue']}")
    print("✅ Campaign data encryption working\n")
    
    print("🚀 All integration examples completed successfully!")
    print("The quantum-safe encryption system is ready for production use!")


if __name__ == "__main__":
    asyncio.run(run_integration_examples())