# Overview

JusMatrix AI is a mobile-first AI-powered legal assistant application that helps users with legal questions and connects them to lawyers. The application provides an intuitive chat interface where users can ask legal questions and receive AI-generated responses, with options to upload documents and connect to real lawyers for complex matters. The app features Google Meet video integration with automated email notifications via Resend. The project is built as a full-stack TypeScript application with a React frontend and Express backend.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture

The client is built with React and TypeScript, utilizing a comprehensive responsive design approach:

- **UI Framework**: React with TypeScript for type safety
- **Styling**: Tailwind CSS with a custom dark theme and shadcn/ui component library
- **State Management**: React hooks for local state, TanStack Query for server state
- **Responsive Design**: Fully optimized for all screen sizes with mobile-first approach
  - **Mobile**: max-w-sm (384px) - Touch-optimized with 44px minimum touch targets
  - **Tablet**: max-w-2xl (672px) - Adaptive layout with improved spacing
  - **Laptop**: max-w-4xl (896px) - Enhanced content width and typography
  - **Desktop**: max-w-5xl (1024px) - Full utilization of available space
- **Component Structure**: Modular components including Logo, NavigationMenu, UploadMenu, ConnectModal
- **Routing**: Simple screen-based navigation (Home → Chat) without complex routing
- **Typography**: Responsive scaling with proper readability across all devices

## Backend Architecture

The server follows a RESTful API pattern with Express.js:

- **Framework**: Express.js with TypeScript
- **API Design**: RESTful endpoints for chat functionality and file uploads
- **Middleware**: JSON parsing, CORS handling, request logging, and error handling
- **Development Setup**: Vite integration for development with HMR support
- **Storage Interface**: Abstracted storage layer with in-memory implementation for development

## Data Storage Solutions

## AI Response System

The application features a lawyer-like conversational AI system with scenario-based intake:

### Conversational Logic (First 3 Questions)
- **Natural Dialogue**: Empathetic, inquisitive approach without announcing actions
- **Scenario Detection**: Identifies crisis situations vs. general inquiries:
  - Divorce shock/abandonment
  - Domestic abuse
  - Child custody crisis
  - Financial control/infidelity
  - Substance abuse/mental health
  - Gray divorce (long-term marriage ending)
  - General intake (default)
- **State Pattern Matching**: Automatically detects U.S. states in user input
- **Tailored Questioning**: Each scenario has specific questions designed to understand the user's situation
- **Mandatory Disclaimers**:
  - Initial disclaimer shown on chat start
  - Response disclaimer attached to all substantive answers (after question 3)

### Substantive Responses (After Question 3)
- **External API Integration**: Connects to http://localhost:8000/api/v1/qa/ask using keyword search mode
- **Conversation Context**: Automatically includes the previous 3 Q&A pairs with each new question
  - Helps maintain conversation continuity
  - Allows AI to understand follow-up questions
  - Properly formatted as Q1/A1, Q2/A2, Q3/A3 pairs
- **Intelligent Fallback**: Uses local Q&A knowledge base when external API is unavailable
- **Smart Context Extraction**: Filters out system/loading messages to ensure only real Q&A pairs are sent
- **Response Format**:
  - **Intake Questions 1-3**: Plain text empathetic questions tailored to the scenario
  - **Response 4+ (After Intake)**: All responses use structured format with:
    - 📝 Summary of the outcome displayed upfront
    - "Show Detailed Extracted Data" expandable dropdown button
    - Detailed information in expandable section
    - Disclaimer attached to all responses
  - **Old chats from history**: Automatically skip intake, all responses use structured format

The application uses a hybrid approach for data persistence:

- **Database**: PostgreSQL with Drizzle ORM for schema management
- **Schema Design**: Normalized tables for users, conversations, and messages
- **Development Storage**: In-memory storage implementation for rapid development
- **Connection**: Neon Database serverless PostgreSQL for production
- **Migrations**: Drizzle Kit for database schema migrations

## Authentication and Authorization

The current implementation includes:

- **User Schema**: Basic user model with username/password fields
- **Session Management**: PostgreSQL session store integration (connect-pg-simple)
- **Development Mode**: Simplified authentication for rapid prototyping

## Key Features

- **AI Chat Interface**: Real-time chat with AI legal assistant
- **Expandable Profile Icon**: Click the profile icon to view username and token balance
  - Smooth slide-in animation with 300ms transition
  - Auto-collapses after 4 seconds
  - Can be manually toggled by clicking
  - Available on both home and chat pages
- **Document Upload**: Support for document, camera, and gallery uploads
- **Lawyer Connection**: Modal system for connecting users to real lawyers with smart banner visibility
  - Banner shows when chatting with a lawyer or planning to schedule
  - Automatically hides after meeting is successfully scheduled
  - Reappears when selecting a different lawyer
  - Displays reduced token rates: 3-6 tokens/min for chat, 280-550 tokens/hr for meetings
  - **Real-time Token Deduction**: Automatic token deduction system for lawyer chats
    - Tokens deducted every minute based on lawyer's chat rate
    - Visual feedback with pulsing "-X tokens" indicator for 2 seconds
    - Real-time balance updates via React Query
    - Automatic chat termination when tokens insufficient with clear warning
    - Triple protection against overcharging: immediate timer stop, ref guard, and callback check
- **Video Meeting Integration**: Google Meet video calls with automated email notifications
  - Static Google Meet link: https://meet.google.com/uca-nwow-bnz
  - Automated confirmation emails sent via Resend to harshitvashisth76@gmail.com
  - Meeting details include date, time, duration, token cost, and direct meeting link
- **Legal Q&A System**: Predefined legal questions and responses
- **Mobile Navigation**: Hamburger menu with navigation options
- **Quick Actions**: Instant access to common legal consultation topics
- **Token Recharge System**: Stripe-powered payment integration for purchasing tokens
  - Four token packages: Starter (500/$4.99), Basic (1000/$9.99), Pro (2500/$19.99), Premium (5000/$34.99)
  - Secure server-side package validation to prevent tampering
  - Support for all US payment methods (cards, Apple Pay, Google Pay, etc.)
  - Automatic token credit after successful payment via webhook
  - Real-time balance updates in navigation menu

# External Dependencies

## Core Technologies

- **Runtime**: Node.js with ES modules
- **Database**: Neon Database (PostgreSQL serverless)
- **ORM**: Drizzle ORM with PostgreSQL dialect
- **UI Components**: Radix UI primitives with shadcn/ui
- **Styling**: Tailwind CSS with custom theming

## Development Tools

- **Build System**: Vite for frontend, esbuild for backend
- **Type Checking**: TypeScript with strict configuration
- **Development Server**: Express with Vite middleware for HMR
- **CSS Processing**: PostCSS with Tailwind and Autoprefixer

## Third-Party Libraries

- **State Management**: TanStack React Query for server state
- **Form Handling**: React Hook Form with Zod validation
- **Date Utilities**: date-fns for date manipulation
- **UI Animations**: Embla Carousel for carousel components
- **Icons**: Lucide React for consistent iconography
- **Utilities**: clsx and class-variance-authority for conditional styling

## Deployment Configuration

- **Production Build**: Optimized builds for both client and server
- **Environment Variables**: DATABASE_URL for database connection
- **Session Storage**: PostgreSQL-backed sessions for production
- **Asset Handling**: Static file serving with Express