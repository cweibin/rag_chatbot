# RAG Chatbot Frontend

A modern Next.js 14 frontend application for the RAG Chatbot, featuring real-time streaming responses, intelligent conversation management, and a responsive user interface.

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript (strict mode)
- **UI Library**: React 18
- **Component Library**: Ant Design 5
- **Styling**: TailwindCSS
- **State Management**: Zustand
- **Data Fetching**: TanStack Query
- **HTTP Client**: Axios
- **Streaming**: Server-Sent Events (SSE)

## Project Structure

```
frontend/
├── app/                        # Next.js App Router
│   ├── layout.tsx              # Root layout with Ant Design config
│   ├── page.tsx                # Home page (redirects to chat)
│   ├── globals.css             # Global styles
│   │
│   ├── (auth)/                 # Auth pages (no sidebar)
│   │   ├── login/page.tsx      # Login page
│   │   └── layout.tsx          # Auth layout
│   │
│   ├── (main)/                 # Main pages (with sidebar)
│   │   ├── chat/page.tsx       # Chat interface
│   │   ├── history/page.tsx    # Conversation history
│   │   └── layout.tsx          # Main layout with sidebar
│   │
│   └── api/                    # API routes (BFF)
│       └── chat/route.ts       # Chat API proxy
│
├── components/
│   ├── ui/                     # Basic UI components
│   ├── chat/                   # Chat-specific components
│   ├── layout/                 # Layout components
│   └── common/                 # Shared components
│
├── lib/                        # Utilities
│   ├── api.ts                  # Axios API client
│   ├── sse.ts                  # SSE handling
│   ├── auth.ts                 # Auth utilities
│   └── utils.ts                # Helper functions
│
├── hooks/                      # Custom React hooks
│   ├── useChat.ts              # Chat functionality
│   ├── useSession.ts           # Session management
│   └── useStreaming.ts         # SSE streaming
│
├── stores/                     # Zustand stores
│   ├── chatStore.ts            # Chat state
│   ├── authStore.ts            # Auth state
│   └── uiStore.ts              # UI state
│
└── types/                      # TypeScript definitions
    ├── chat.ts                 # Chat types
    ├── user.ts                 # User types
    └── api.ts                  # API types
```

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn or pnpm

### Installation

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Start development server
npm run dev
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `BACKEND_URL` | Backend API URL (server-side) | `http://localhost:8000` |
| `NEXT_PUBLIC_API_URL` | Public API URL (client-side) | `http://localhost:3000/api/backend` |
| `JWT_SECRET` | JWT secret for cookie signing | - |
| `NODE_ENV` | Environment mode | `development` |

## Features

### Chat Interface
- Real-time streaming responses via SSE
- Message bubbles with user/assistant differentiation
- Source reference display for RAG responses
- Copy message functionality
- Responsive design

### Authentication
- Login/Register forms
- Session management
- Protected routes
- Google OAuth ready

### Conversation Management
- Conversation history
- Search functionality
- Delete conversations
- New conversation creation

### UI Components
- Responsive sidebar with collapse
- Header with user menu
- Loading states and skeletons
- Error boundaries
- Empty states

## Scripts

```bash
# Development
npm run dev

# Build for production
npm run build

# Start production server
npm run start

# Lint code
npm run lint

# Type check
npm run type-check
```

## Docker

Build and run with Docker:

```bash
# Build image
docker build -t rag-chatbot-frontend .

# Run container
docker run -p 3000:3000 rag-chatbot-frontend
```

## Development Guidelines

### Component Structure
- Use functional components with hooks
- Follow single responsibility principle
- Extract reusable logic to custom hooks

### State Management
- Use Zustand for client state
- Use TanStack Query for server state
- Keep stores minimal and focused

### Styling
- Use TailwindCSS for utility classes
- Use Ant Design for complex components
- Follow mobile-first responsive design

### TypeScript
- Enable strict mode
- Define types in `types/` directory
- Use interfaces for object shapes

## API Integration

The frontend uses a BFF (Backend for Frontend) pattern through Next.js API routes:

- `/api/chat` - Chat endpoints (proxy to backend)
- Handles SSE streaming
- Manages authentication cookies

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## License

Private - All rights reserved.
