# NMIMS SRB Frontend

Clean, professional Next.js frontend for the NMIMS Student Resource Book RAG Assistant.

## Features

- 🎨 **Elegant Design** - Crimson depth background matching NMIMS branding
- 💬 **Real-time Chat** - Conversational interface with context memory
- 📚 **Source Attribution** - Shows exactly where answers come from
- 📊 **Confidence Scores** - Visual confidence breakdown for each answer
- 📱 **Responsive** - Works on desktop, tablet, and mobile
- ⚡ **Fast** - Built with Next.js 15 and React 18

## Tech Stack

- **Framework**: Next.js 15 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Components**: shadcn/ui
- **Icons**: Lucide React
- **HTTP Client**: Axios

## Prerequisites

- Node.js 18+
- npm or yarn or pnpm
- FastAPI backend running on `http://localhost:8000`

## Installation

### 1. Install Dependencies

```bash
npm install
# or
yarn install
# or
pnpm install
```

### 2. Configure Environment

Create `.env.local` file:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Add NMIMS Logo

Place `nmims_black_logo.jpg` in the `public/` directory.

## Development

Start the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Build for Production

```bash
npm run build
npm start
```

## Project Structure

```
frontend/
├── app/
│   ├── page.tsx          # Landing page
│   ├── chat/
│   │   └── page.tsx      # Chat interface
│   ├── layout.tsx        # Root layout
│   └── globals.css       # Global styles
├── components/
│   └── ui/               # shadcn/ui components
│       ├── button.tsx
│       ├── input.tsx
│       └── card.tsx
├── lib/
│   ├── api.ts            # API client
│   └── utils.ts          # Utilities
├── public/
│   └── nmims_black_logo.jpg
└── package.json
```

## Pages

### Landing Page (`/`)

- Hero section with NMIMS logo
- Search box for direct queries
- Sample question buttons
- Get Started CTA

### Chat Interface (`/chat`)

- Split-screen layout
- Chat area (left) - User/assistant messages
- Sources panel (right) - Source attribution and confidence
- Real-time messaging
- Session-based conversations

## Components

### Chat Messages

- **User messages**: Right-aligned, subtle background
- **Assistant messages**: Left-aligned, darker background
- **Loading state**: Animated spinner

### Sources Panel

- Source cards with database type (Vector/Graph)
- Page numbers and relevance scores
- Confidence breakdown visualization

### Confidence Visualization

- Overall confidence progress bar
- Detailed metrics (retrieval, grounding, citations)
- Color-coded (green for high confidence)

## API Integration

The frontend connects to the FastAPI backend:

```typescript
import { api } from '@/lib/api';

// Single query
const response = await api.query({
  query: "What is the attendance requirement?",
  include_sources: true,
  include_confidence: true,
});

// Conversational chat
const chatResponse = await api.chat({
  session_id: "user123",
  query: "Tell me more about that",
  include_sources: true,
  include_confidence: true,
});
```

## Styling

### Color Palette

Based on NMIMS black logo:

- **Background**: Radial gradient from black to crimson (#000000 → #2b0707)
- **Cards**: Black with opacity (bg-black/40)
- **Borders**: White with low opacity (border-white/10)
- **Text**: White and gray variants
- **Accents**: Green for confidence bars

### Responsive Breakpoints

- **Mobile**: < 640px (sm)
- **Tablet**: 640px - 1024px (md, lg)
- **Desktop**: > 1024px (lg+)

Sources panel hidden on mobile/tablet, accessible via toggle.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | FastAPI backend URL | `http://localhost:8000` |

## Deployment

### Vercel (Recommended)

```bash
vercel deploy
```

### Docker

```bash
docker build -t nmims-frontend .
docker run -p 3000:3000 nmims-frontend
```

### Static Export

```bash
npm run build
# Deploy the 'out' directory to any static host
```

## Troubleshooting

### API Connection Issues

- Verify backend is running: `curl http://localhost:8000/health`
- Check `NEXT_PUBLIC_API_URL` in `.env.local`
- Check CORS settings in FastAPI backend

### Logo Not Showing

- Ensure `nmims_black_logo.jpg` is in `public/` directory
- Clear Next.js cache: `rm -rf .next`

### Styling Issues

- Clear browser cache
- Restart dev server
- Check Tailwind config

## Performance

- **Initial load**: < 2s
- **Route changes**: < 500ms
- **API queries**: 10-15s (backend processing)
- **UI updates**: Real-time

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## License

Internal NMIMS project - All rights reserved
