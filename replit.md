# Overview

A Telegram bot that allows users to download YouTube videos directly through chat messages. Users can send YouTube URLs to the bot, which will process the video, download it using yt-dlp, and send the file back to the user via Telegram. The bot includes rate limiting, file size validation, and support for various YouTube URL formats.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- **Technology**: Python-telegram-bot library for Telegram API integration
- **Architecture Pattern**: Asynchronous event-driven handlers
- **Command Structure**: Command handlers for `/start` and `/help`, message handlers for URL processing
- **Rationale**: Provides robust async support and clean handler-based architecture for managing different types of user interactions

## Video Processing
- **Download Engine**: yt-dlp library for YouTube video extraction and downloading
- **Processing Flow**: URL validation → video info extraction → download → file transfer to user
- **Quality Selection**: Configurable preferred quality (720p default) with automatic fallback
- **File Management**: Temporary file system storage with automatic cleanup

## Rate Limiting & Security
- **Rate Limiting**: In-memory tracking of user requests (5 requests per 60-second window)
- **File Size Limits**: 50MB maximum to comply with Telegram bot API limits
- **URL Validation**: Whitelist-based validation for supported YouTube domains
- **Filename Sanitization**: Safe filename generation to prevent file system issues

## Configuration Management
- **Environment Variables**: Bot token and optional settings via environment variables
- **Centralized Config**: Single config.py file for all application settings
- **Logging**: Structured logging with configurable levels
- **Temporary Storage**: Uses system temp directory for downloads with automatic cleanup

## Error Handling
- **Graceful Degradation**: Comprehensive error handling with user-friendly messages
- **Async Safety**: Proper executor usage for blocking operations (yt-dlp)
- **Resource Management**: Automatic cleanup of temporary files and directories

# External Dependencies

## Telegram Integration
- **python-telegram-bot**: Official Telegram Bot API wrapper
- **Telegram Bot API**: Real-time message handling and file transfers
- **Authentication**: Bot token-based authentication with Telegram

## Video Processing
- **yt-dlp**: YouTube video download library (successor to youtube-dl)
- **YouTube API**: Indirect usage through yt-dlp for video metadata and streaming URLs
- **FFmpeg**: Required by yt-dlp for video/audio processing (implicit dependency)

## System Dependencies
- **Python asyncio**: Asynchronous runtime for non-blocking operations
- **File System**: Temporary directory usage for video storage during processing
- **Network**: HTTP/HTTPS for YouTube content retrieval and Telegram API communication