"""RabbitMQ task queue for background processing."""

import asyncio
import json
import logging
from typing import Any, Callable, Coroutine

import aio_pika
from aio_pika import Message
from aio_pika.abc import AbstractIncomingMessage

from app.config import settings

logger = logging.getLogger(__name__)


class TaskQueue:
    """RabbitMQ-based task queue for background job processing."""

    def __init__(self, url: str | None = None) -> None:
        """
        Initialize task queue.

        Args:
            url: RabbitMQ connection URL (default from settings)
        """
        self.url = url or settings.rabbitmq_url
        self.connection: aio_pika.RobustConnection | None = None
        self.channel: aio_pika.Channel | None = None
        self.handlers: dict[str, Callable[..., Coroutine[Any, Any, Any]]] = {}
        self._is_connected = False

    async def connect(self) -> None:
        """Establish connection to RabbitMQ."""
        if self._is_connected:
            return

        try:
            self.connection = await aio_pika.connect_robust(self.url)
            self.channel = await self.connection.channel()
            await self.channel.set_qos(prefetch_count=10)
            self._is_connected = True
            logger.info("Connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    async def disconnect(self) -> None:
        """Close connection to RabbitMQ."""
        if self.connection:
            await self.connection.close()
            self._is_connected = False
            logger.info("Disconnected from RabbitMQ")

    def register_handler(
        self,
        task_type: str,
        handler: Callable[..., Coroutine[Any, Any, Any]],
    ) -> None:
        """
        Register a handler for a task type.

        Args:
            task_type: Type of task this handler processes
            handler: Async function to handle the task
        """
        self.handlers[task_type] = handler
        logger.info(f"Registered handler for task type: {task_type}")

    async def enqueue(
        self,
        task_type: str,
        payload: dict[str, Any],
        queue_name: str = "document_tasks",
        priority: int = 0,
    ) -> bool:
        """
        Add a task to the queue.

        Args:
            task_type: Type of task
            payload: Task payload/data
            queue_name: Name of the queue to use
            priority: Task priority (0-9, higher = more priority)

        Returns:
            True if task was enqueued successfully
        """
        if not self._is_connected or not self.channel:
            logger.warning("Not connected to RabbitMQ, cannot enqueue task")
            return False

        try:
            # Declare queue
            queue = await self.channel.declare_queue(
                queue_name,
                durable=True,
                arguments={"x-max-priority": 10},
            )

            # Create message
            task_data = {
                "type": task_type,
                "payload": payload,
            }
            message = Message(
                body=json.dumps(task_data).encode(),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                priority=priority,
            )

            # Publish message
            await self.channel.default_exchange.publish(
                message,
                routing_key=queue_name,
            )

            logger.info(f"Enqueued task: {task_type}")
            return True

        except Exception as e:
            logger.error(f"Failed to enqueue task: {e}")
            return False

    async def enqueue_sync_fallback(
        self,
        task_type: str,
        payload: dict[str, Any],
    ) -> bool:
        """
        Synchronous fallback for enqueueing when not connected.
        Handles the task immediately in the current process.

        Args:
            task_type: Type of task
            payload: Task payload/data

        Returns:
            True if task was handled
        """
        handler = self.handlers.get(task_type)
        if handler:
            try:
                await handler(**payload)
                return True
            except Exception as e:
                logger.error(f"Error in sync fallback handler: {e}")
                return False
        return False

    async def start_consumer(
        self,
        queue_name: str = "document_tasks",
    ) -> None:
        """
        Start consuming tasks from the queue.

        Args:
            queue_name: Name of the queue to consume from
        """
        if not self._is_connected or not self.channel:
            logger.error("Not connected to RabbitMQ, cannot start consumer")
            return

        # Declare queue
        queue = await self.channel.declare_queue(
            queue_name,
            durable=True,
            arguments={"x-max-priority": 10},
        )

        async def process_message(message: AbstractIncomingMessage) -> None:
            """Process a single message."""
            async with message.process():
                try:
                    data = json.loads(message.body.decode())
                    task_type = data.get("type")
                    payload = data.get("payload", {})

                    handler = self.handlers.get(task_type)
                    if handler:
                        await handler(**payload)
                    else:
                        logger.warning(f"No handler for task type: {task_type}")

                except Exception as e:
                    logger.error(f"Error processing message: {e}")
                    raise

        # Start consuming
        await queue.consume(process_message)
        logger.info(f"Started consuming from queue: {queue_name}")

    async def run_forever(self) -> None:
        """Run the consumer indefinitely."""
        if not self._is_connected:
            logger.error("Not connected to RabbitMQ")
            return

        logger.info("Task queue consumer running...")
        try:
            # Keep the connection alive
            while self._is_connected:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            logger.info("Task queue consumer stopped")
        except Exception as e:
            logger.error(f"Task queue consumer error: {e}")


# Singleton instance
task_queue = TaskQueue()
