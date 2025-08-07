# AI Sourcer Frontend

A modern, responsive frontend for the AI Sourcer platform built with Next.js, TypeScript, and Tailwind CSS.

## 🚀 Features

- **Modern Stack**: Next.js 14, React 18, TypeScript, Tailwind CSS
- **Authentication**: Supabase Auth with JWT tokens
- **API Integration**: Typed API client for backend communication
- **Responsive Design**: Mobile-first design with Tailwind CSS
- **State Management**: React Context and hooks
- **Form Handling**: React Hook Form with Zod validation
- **Animations**: Framer Motion for smooth interactions
- **Testing**: Jest and React Testing Library
- **Code Quality**: ESLint, Prettier, TypeScript strict mode

## 📋 Prerequisites

- **Node.js 18+**
- **npm 8+**
- **Backend API** running (see backend README)
- **Supabase Project** with authentication enabled

## 🛠️ Installation

1. **Install Dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Environment Configuration**
   ```bash
   cp .env.example .env.local
   # Edit .env.local with your actual values
   ```

3. **Required Environment Variables**
   ```bash
   # Supabase Configuration
   NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
   NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
   
   # Backend API
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

## 🚀 Development

### Start Development Server
```bash
npm run dev
```

The application will be available at http://localhost:3000

### Build for Production
```bash
npm run build
npm start
```

### Code Quality
```bash
npm run lint          # Run ESLint
npm run lint:fix      # Fix ESLint issues
npm run type-check    # TypeScript type checking
```

### Testing
```bash
npm test              # Run tests
npm run test:watch    # Run tests in watch mode
npm run test:coverage # Run tests with coverage
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── components/           # Reusable UI components
│   │   ├── ui/              # Base UI components (Button, Input, etc.)
│   │   ├── CandidateCard.tsx
│   │   ├── JobDescriptionForm.tsx
│   │   └── Layout.tsx
│   ├── hooks/               # Custom React hooks
│   │   └── useAuth.ts       # Authentication hook
│   ├── lib/                 # Utility libraries
│   │   ├── api-client.ts    # API client
│   │   └── supabase.ts      # Supabase configuration
│   ├── pages/               # Next.js pages
│   │   ├── auth/            # Authentication pages
│   │   ├── dashboard.tsx    # Main dashboard
│   │   ├── parse.tsx        # Job description parsing
│   │   └── _app.tsx         # App configuration
│   ├── styles/              # Global styles
│   │   └── globals.css      # Tailwind CSS and custom styles
│   ├── types/               # TypeScript type definitions
│   │   └── api.ts           # API types
│   └── utils/               # Utility functions
│       └── index.ts         # Common utilities
├── public/                  # Static assets
├── tailwind.config.js       # Tailwind CSS configuration
├── next.config.js           # Next.js configuration
└── tsconfig.json           # TypeScript configuration
```

## 🎨 Design System

### Colors
- **Primary**: Blue tones for main actions and branding
- **Secondary**: Gray tones for text and backgrounds
- **Success**: Green for positive actions and feedback
- **Warning**: Yellow/Orange for warnings and attention
- **Error**: Red for errors and destructive actions

### Typography
- **Font**: Inter (system font fallback)
- **Mono**: JetBrains Mono for code
- **Scales**: Tailwind's default type scale

### Components
- **Buttons**: Multiple variants (primary, secondary, outline, ghost)
- **Forms**: Consistent input styling with validation states
- **Cards**: Flexible container components
- **Badges**: Status and category indicators

## 🔐 Authentication Flow

1. **Sign In/Up**: Email/password or OAuth (Google, GitHub)
2. **JWT Tokens**: Stored securely and auto-refreshed
3. **Protected Routes**: Automatic redirect to sign-in
4. **Role-Based Access**: Admin, recruiter, user roles

## 📡 API Integration

### API Client Features
- **Typed Methods**: Full TypeScript support
- **Error Handling**: User-friendly error messages
- **Authentication**: Automatic token management
- **Request/Response Logging**: Development debugging

### Key Endpoints
```typescript
// Job Description Parsing
api.parseJobDescription(data)
api.getJob(jobId)
api.updateJob(jobId, updates)

// Candidate Search
api.searchCandidates(jobId, params)
api.getJobCandidates(jobId, filters)
api.shortlistCandidates(jobId, data)

// Outreach Messages
api.generateOutreach(jobId, candidateId, params)
api.generateBulkOutreach(jobId, candidateIds, params)
api.getCandidateMessages(jobId, candidateId)
```

## 🧪 Testing Strategy

### Unit Tests
- Component rendering and behavior
- Hook functionality
- Utility function logic
- API client methods

### Integration Tests
- User authentication flows
- Form submissions
- API integrations

### E2E Tests (Future)
- Complete user workflows
- Cross-browser compatibility

## 📱 Responsive Design

### Breakpoints
- **Mobile**: < 640px
- **Tablet**: 640px - 1024px
- **Desktop**: > 1024px

### Mobile-First Approach
- Base styles for mobile
- Progressive enhancement for larger screens
- Touch-friendly interactions

## ⚡ Performance Optimizations

### Next.js Features
- **Automatic Code Splitting**: Route-based splitting
- **Image Optimization**: Next.js Image component
- **Static Generation**: Pre-built pages where possible
- **Bundle Analysis**: Webpack bundle analyzer

### React Optimizations
- **Lazy Loading**: Dynamic imports for heavy components
- **Memoization**: React.memo and useMemo where appropriate
- **Debounced Inputs**: Search and form inputs

## 🚀 Deployment

### Vercel (Recommended)
```bash
npm install -g vercel
vercel
```

### Docker
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

### Environment Variables
Ensure all `NEXT_PUBLIC_*` variables are set in your deployment environment.

## 🛠️ Development Guidelines

### Code Style
- **ESLint**: Enforce code quality rules
- **Prettier**: Consistent code formatting
- **TypeScript**: Strict mode enabled
- **Imports**: Absolute imports with `@/` prefix

### Component Guidelines
- **Single Responsibility**: One component, one purpose
- **Props Interface**: Always define TypeScript interfaces
- **Error Boundaries**: Wrap error-prone components
- **Accessibility**: ARIA labels and keyboard navigation

### State Management
- **Local State**: useState for component-specific state
- **Global State**: React Context for shared state
- **Server State**: React Query for API data
- **Form State**: React Hook Form for complex forms

## 🔧 Customization

### Theme Configuration
Edit `tailwind.config.js` to customize:
- Colors and gradients
- Spacing and sizing
- Typography scales
- Animation timings

### Component Variants
Base UI components support multiple variants:
```typescript
<Button variant="primary" size="lg" loading={true} />
<Input variant="filled" error="Required field" />
<Card variant="elevated" hover={true} />
```

## 📊 Analytics & Monitoring

### Built-in Logging
- API request/response logging
- Error boundary error logging
- User interaction tracking

### External Services (Optional)
- **Vercel Analytics**: Performance monitoring
- **Sentry**: Error tracking
- **PostHog**: User analytics

## 🤝 Contributing

1. **Code Quality**: Run linting and type checking
2. **Testing**: Add tests for new features
3. **Documentation**: Update README for changes
4. **Responsive**: Test on multiple screen sizes

## 📄 License

MIT License - see LICENSE file for details.

---

**AI Sourcer Frontend v0.1.0** - Modern React application for intelligent candidate sourcing