# NMIMS SRB Frontend - Quick Start

## Prerequisites

1. **Node.js 18+** installed
2. **FastAPI backend** running on `http://localhost:8000`
3. **NMIMS logo** already in `public/` directory ✅

## Installation (One-Time Setup)

### Windows

```bash
# Run the installation script
install.bat
```

### Linux/Mac

```bash
npm install
```

## Running the Frontend

### Windows

```bash
# Run the startup script
start.bat
```

### Linux/Mac

```bash
npm run dev
```

The frontend will be available at: **http://localhost:3000**

## First Time Setup

1. **Start the Backend** (if not already running):
   ```bash
   cd ../rag-core
   python -m api.app
   ```

2. **Start the Frontend**:
   ```bash
   cd frontend
   npm run dev
   ```

3. **Open Browser**:
   - Navigate to http://localhost:3000
   - You should see the NMIMS landing page

## Usage

### Landing Page

- Type your question in the search box
- Or click on sample questions
- Click "Get Started" to go directly to chat

### Chat Interface

- Ask questions in the input box
- View sources in the right panel (desktop)
- See confidence scores for each answer
- Continue the conversation with follow-up questions

## Troubleshooting

### "Cannot connect to API"

**Solution**: Make sure the backend is running

```bash
# Check if backend is alive
curl http://localhost:8000/health

# If not, start it
cd ../rag-core
python -m api.app
```

### "Logo not showing"

**Solution**: The logo should already be in `public/nmims_black_logo.jpg`

If missing:
```bash
cp ../nmims_black_logo.jpg public/
```

### Port 3000 already in use

**Solution**: Use a different port

```bash
npm run dev -- -p 3001
```

Then open http://localhost:3001

### Dependencies not installed

**Solution**: Run the install script again

```bash
npm install
```

## Development

### File Structure

```
frontend/
├── app/
│   ├── page.tsx          # Landing page
│   ├── chat/page.tsx     # Chat interface
│   └── layout.tsx        # Root layout
├── components/ui/        # UI components
├── lib/api.ts           # API client
└── public/              # Static files (logo)
```

### Making Changes

1. Edit files in `app/` or `components/`
2. Save - the page will auto-reload
3. Changes appear instantly (hot reload)

### Building for Production

```bash
npm run build
npm start
```

## Features

✅ Clean, professional design
✅ Crimson depth background
✅ Real-time chat interface
✅ Source attribution panel
✅ Confidence visualization
✅ Responsive (mobile-friendly)
✅ Dark theme
✅ Fast performance

## Next Steps

- Customize colors in `tailwind.config.ts`
- Add more pages
- Deploy to Vercel/Netlify
- Add authentication

## Support

- Check `README.md` for detailed documentation
- Review API integration in `lib/api.ts`
- See component examples in `components/ui/`

---

**You're all set!** 🎉

Start the backend, run `npm run dev`, and open http://localhost:3000
