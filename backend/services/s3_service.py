"""
AWS S3 file storage service for media and documents
"""

import aioboto3
import asyncio
from typing import Optional, Dict, Any, List, BinaryIO
from datetime import datetime, timedelta
import hashlib
import mimetypes
import uuid
from pathlib import Path

from core.config_secure import settings
from core.cache import cache, cached


class S3Service:
    """AWS S3 service for file storage"""
    
    def __init__(self):
        self.bucket_name = settings.S3_BUCKET_NAME
        self.region = settings.AWS_REGION
        self.cloudfront_url = settings.CLOUDFRONT_URL  # Optional CDN
        
        # File size limits
        self.MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
        self.MAX_IMAGE_SIZE = 10 * 1024 * 1024   # 10MB
        self.MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500MB
        
        # Allowed file types
        self.ALLOWED_IMAGE_TYPES = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'image/svg+xml', 'image/bmp'
        }
        self.ALLOWED_VIDEO_TYPES = {
            'video/mp4', 'video/mpeg', 'video/quicktime',
            'video/x-msvideo', 'video/webm'
        }
        self.ALLOWED_DOCUMENT_TYPES = {
            'application/pdf', 'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'text/plain', 'text/csv'
        }
    
    async def upload_file(
        self,
        file_data: bytes,
        filename: str,
        workspace_id: str,
        folder: str = "uploads",
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Upload file to S3"""
        
        # Validate file
        if len(file_data) > self.MAX_FILE_SIZE:
            raise ValueError(f"File size exceeds maximum of {self.MAX_FILE_SIZE} bytes")
        
        # Determine content type
        if not content_type:
            content_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
        
        # Validate content type
        if not self._is_allowed_file_type(content_type):
            raise ValueError(f"File type {content_type} is not allowed")
        
        # Generate unique key
        file_extension = Path(filename).suffix
        file_hash = hashlib.sha256(file_data).hexdigest()[:8]
        unique_id = str(uuid.uuid4())[:8]
        key = f"{folder}/{workspace_id}/{datetime.utcnow().strftime('%Y/%m/%d')}/{unique_id}-{file_hash}{file_extension}"
        
        # Prepare metadata
        upload_metadata = {
            'workspace_id': workspace_id,
            'original_filename': filename,
            'upload_timestamp': datetime.utcnow().isoformat(),
            'file_hash': hashlib.sha256(file_data).hexdigest()
        }
        if metadata:
            upload_metadata.update(metadata)
        
        # Upload to S3
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            # Upload file
            await s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=file_data,
                ContentType=content_type,
                Metadata=upload_metadata,
                ServerSideEncryption='AES256',
                StorageClass='INTELLIGENT_TIERING'  # Cost optimization
            )
            
            # Generate URLs
            s3_url = f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"
            cdn_url = f"{self.cloudfront_url}/{key}" if self.cloudfront_url else s3_url
            
            # Get presigned URL for temporary access
            presigned_url = await s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=3600  # 1 hour
            )
            
            return {
                'key': key,
                's3_url': s3_url,
                'cdn_url': cdn_url,
                'presigned_url': presigned_url,
                'content_type': content_type,
                'size': len(file_data),
                'metadata': upload_metadata
            }
    
    async def upload_image(
        self,
        image_data: bytes,
        filename: str,
        workspace_id: str,
        optimize: bool = True,
        sizes: Optional[List[Dict[str, int]]] = None
    ) -> Dict[str, Any]:
        """Upload image with optional optimization and resizing"""
        
        # Validate image size
        if len(image_data) > self.MAX_IMAGE_SIZE:
            raise ValueError(f"Image size exceeds maximum of {self.MAX_IMAGE_SIZE} bytes")
        
        # Detect content type
        content_type = mimetypes.guess_type(filename)[0]
        if content_type not in self.ALLOWED_IMAGE_TYPES:
            raise ValueError(f"Image type {content_type} is not allowed")
        
        # Default sizes for responsive images
        if sizes is None:
            sizes = [
                {'width': 150, 'height': 150, 'suffix': 'thumb'},
                {'width': 400, 'height': 400, 'suffix': 'small'},
                {'width': 800, 'height': 800, 'suffix': 'medium'},
                {'width': 1200, 'height': 1200, 'suffix': 'large'}
            ]
        
        # Upload original
        original_result = await self.upload_file(
            image_data,
            filename,
            workspace_id,
            folder='images/original',
            content_type=content_type
        )
        
        results = {
            'original': original_result,
            'sizes': {}
        }
        
        if optimize and sizes:
            # Import PIL for image processing
            from PIL import Image
            import io
            
            # Open original image
            img = Image.open(io.BytesIO(image_data))
            
            # Convert RGBA to RGB if needed
            if img.mode == 'RGBA':
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[3])
                img = rgb_img
            
            # Process each size
            for size_config in sizes:
                # Resize image
                resized = img.copy()
                resized.thumbnail((size_config['width'], size_config['height']), Image.Resampling.LANCZOS)
                
                # Save to bytes
                output = io.BytesIO()
                if content_type == 'image/jpeg':
                    resized.save(output, 'JPEG', quality=85, optimize=True)
                elif content_type == 'image/png':
                    resized.save(output, 'PNG', optimize=True)
                else:
                    resized.save(output, img.format)
                
                output.seek(0)
                
                # Upload resized version
                size_filename = f"{Path(filename).stem}_{size_config['suffix']}{Path(filename).suffix}"
                size_result = await self.upload_file(
                    output.read(),
                    size_filename,
                    workspace_id,
                    folder=f"images/{size_config['suffix']}",
                    content_type=content_type
                )
                
                results['sizes'][size_config['suffix']] = size_result
        
        return results
    
    async def upload_video(
        self,
        video_data: bytes,
        filename: str,
        workspace_id: str,
        generate_thumbnail: bool = True
    ) -> Dict[str, Any]:
        """Upload video with optional thumbnail generation"""
        
        # Validate video size
        if len(video_data) > self.MAX_VIDEO_SIZE:
            raise ValueError(f"Video size exceeds maximum of {self.MAX_VIDEO_SIZE} bytes")
        
        # Detect content type
        content_type = mimetypes.guess_type(filename)[0]
        if content_type not in self.ALLOWED_VIDEO_TYPES:
            raise ValueError(f"Video type {content_type} is not allowed")
        
        # Upload video
        video_result = await self.upload_file(
            video_data,
            filename,
            workspace_id,
            folder='videos',
            content_type=content_type
        )
        
        results = {
            'video': video_result,
            'thumbnail': None
        }
        
        # Generate thumbnail if requested
        if generate_thumbnail:
            # This would require ffmpeg or similar
            # For now, return placeholder
            results['thumbnail'] = {
                'status': 'pending',
                'message': 'Thumbnail generation queued'
            }
        
        return results
    
    async def get_file(self, key: str) -> bytes:
        """Download file from S3"""
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            response = await s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            return await response['Body'].read()
    
    async def delete_file(self, key: str) -> bool:
        """Delete file from S3"""
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            await s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            
            return True
    
    async def generate_presigned_url(
        self,
        key: str,
        expires_in: int = 3600,
        http_method: str = 'GET'
    ) -> str:
        """Generate presigned URL for temporary access"""
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            if http_method == 'GET':
                return await s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': self.bucket_name, 'Key': key},
                    ExpiresIn=expires_in
                )
            elif http_method == 'PUT':
                return await s3_client.generate_presigned_url(
                    'put_object',
                    Params={'Bucket': self.bucket_name, 'Key': key},
                    ExpiresIn=expires_in
                )
    
    async def generate_presigned_post(
        self,
        key_prefix: str,
        workspace_id: str,
        expires_in: int = 3600,
        max_size: int = 10 * 1024 * 1024
    ) -> Dict[str, Any]:
        """Generate presigned POST for direct browser uploads"""
        
        key = f"{key_prefix}/{workspace_id}/${filename}"
        
        conditions = [
            {"bucket": self.bucket_name},
            ["starts-with", "$key", f"{key_prefix}/{workspace_id}/"],
            ["content-length-range", 0, max_size],
            {"x-amz-server-side-encryption": "AES256"}
        ]
        
        fields = {
            "x-amz-server-side-encryption": "AES256",
            "x-amz-meta-workspace-id": workspace_id
        }
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            response = await s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=key,
                Fields=fields,
                Conditions=conditions,
                ExpiresIn=expires_in
            )
            
            return response
    
    async def list_files(
        self,
        prefix: str,
        max_keys: int = 100,
        continuation_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """List files in S3 with pagination"""
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            params = {
                'Bucket': self.bucket_name,
                'Prefix': prefix,
                'MaxKeys': max_keys
            }
            
            if continuation_token:
                params['ContinuationToken'] = continuation_token
            
            response = await s3_client.list_objects_v2(**params)
            
            files = []
            for obj in response.get('Contents', []):
                files.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat(),
                    'etag': obj['ETag'].strip('"')
                })
            
            return {
                'files': files,
                'is_truncated': response.get('IsTruncated', False),
                'next_continuation_token': response.get('NextContinuationToken'),
                'key_count': response.get('KeyCount', 0)
            }
    
    async def copy_file(
        self,
        source_key: str,
        destination_key: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Copy file within S3"""
        
        copy_source = {'Bucket': self.bucket_name, 'Key': source_key}
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            # Get original metadata
            head_response = await s3_client.head_object(
                Bucket=self.bucket_name,
                Key=source_key
            )
            
            original_metadata = head_response.get('Metadata', {})
            content_type = head_response.get('ContentType', 'application/octet-stream')
            
            # Merge metadata
            if metadata:
                original_metadata.update(metadata)
            
            # Copy object
            await s3_client.copy_object(
                CopySource=copy_source,
                Bucket=self.bucket_name,
                Key=destination_key,
                ContentType=content_type,
                Metadata=original_metadata,
                MetadataDirective='REPLACE',
                ServerSideEncryption='AES256'
            )
            
            # Generate URLs
            s3_url = f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{destination_key}"
            cdn_url = f"{self.cloudfront_url}/{destination_key}" if self.cloudfront_url else s3_url
            
            return {
                'key': destination_key,
                's3_url': s3_url,
                'cdn_url': cdn_url,
                'content_type': content_type
            }
    
    def _is_allowed_file_type(self, content_type: str) -> bool:
        """Check if file type is allowed"""
        
        allowed_types = (
            self.ALLOWED_IMAGE_TYPES |
            self.ALLOWED_VIDEO_TYPES |
            self.ALLOWED_DOCUMENT_TYPES
        )
        
        return content_type in allowed_types
    
    @cached(ttl=3600, key_prefix="s3_signed_urls")
    async def get_cached_presigned_url(self, key: str) -> str:
        """Get cached presigned URL"""
        
        return await self.generate_presigned_url(key, expires_in=3600)
    
    async def create_bucket_lifecycle_policy(self):
        """Create lifecycle policy for cost optimization"""
        
        lifecycle_policy = {
            'Rules': [
                {
                    'ID': 'DeleteOldTempFiles',
                    'Status': 'Enabled',
                    'Prefix': 'temp/',
                    'Expiration': {
                        'Days': 1
                    }
                },
                {
                    'ID': 'TransitionOldFiles',
                    'Status': 'Enabled',
                    'Transitions': [
                        {
                            'Days': 30,
                            'StorageClass': 'STANDARD_IA'
                        },
                        {
                            'Days': 90,
                            'StorageClass': 'GLACIER'
                        }
                    ]
                },
                {
                    'ID': 'DeleteOldVersions',
                    'Status': 'Enabled',
                    'NoncurrentVersionExpiration': {
                        'NoncurrentDays': 30
                    }
                }
            ]
        }
        
        async with aioboto3.Session().client(
            's3',
            region_name=self.region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY
        ) as s3_client:
            
            await s3_client.put_bucket_lifecycle_configuration(
                Bucket=self.bucket_name,
                LifecycleConfiguration=lifecycle_policy
            )


# Global instance
s3_service = S3Service()