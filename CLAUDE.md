# CLAUDE.md — Nudge Codebase Guide

This file provides context for AI assistants working in this repository.

## Project Overview

**Nudge** is a React SPA (Single Page Application) for student assignment management. It helps students track homework, schedule study sessions with AI suggestions, and receive push notifications for upcoming deadlines.

**Tagline:** "Your Assignments, Clear"
**Target User:** Noah, a University of Bristol Year 3 Modern Languages student

## Tech Stack

| Tool | Version | Purpose |
|------|---------|---------|
| React | 19.2.0 | UI library |
| Vite | 7.2.4 | Build tool & dev server |
| Tailwind CSS | 4.x | Styling |
| ESLint | 9.x | Linting (flat config) |

No backend, no router, no state management library — this is a pure client-side app.

## Repository Structure

```
nudge/
├── index.html            # HTML entry point (PWA meta tags, dark theme color)
├── vite.config.js        # Vite config (React + Tailwind plugins)
├── eslint.config.js      # ESLint flat config (ESLint 9.x format)
├── package.json          # npm scripts and dependencies
├── public/
│   ├── logo.svg          # App branding (3D checkmark)
│   └── sw.js             # Service worker for push notifications
└── src/
    ├── main.jsx          # React root mount with StrictMode
    ├── index.css         # Global styles, CSS variables, Tailwind import
    ├── App.css           # App-specific styles (minimal)
    └── App.jsx           # Entire application (1,653 lines, monolithic)
```

## Development Commands

```bash
npm run dev       # Start dev server with HMR at localhost:5173
npm run build     # Production build to dist/
npm run preview   # Preview production build locally
npm run lint      # Run ESLint on all files
```

## Architecture: Monolithic App.jsx

The entire application lives in `src/App.jsx`. There is no component directory — all components are co-located in this single file.

### Component Map (by line number)

| Component | Line | Description |
|-----------|------|-------------|
| `App` | 217 | Root component, owns all state |
| `SettingsModal` | 446 | User settings (profile, notifications, schedule) |
| `PreferencesOnboardingModal` | 911 | Study preferences onboarding step |
| `NotificationsOnboardingModal` | 1028 | Push notification setup onboarding step |
| `OnboardingChecklist` | 1157 | Initial setup checklist overlay |
| `StudyTimeModal` | 1232 | AI study time suggestion picker |
| `ListView` | 1351 | Task list grouped by urgency |
| `Section` | 1432 | Task group within ListView |
| `AssignmentCard` | 1458 | Individual assignment card |
| `CalendarView` | 1551 | Calendar-based assignment view |

### Key Helper Functions

| Function | Line | Description |
|----------|------|-------------|
| `registerServiceWorker()` | 4 | Registers `/sw.js` for push notifications |
| `requestPushPermission()` | 17 | Requests browser notification permission |
| `getSuggestedTimes()` | 1310 | AI heuristic for optimal study time suggestions |

### Data Constants

| Constant | Line | Description |
|----------|------|-------------|
| `weeklySchedule` | 30 | Noah's weekly class schedule (hard-coded) |
| `taskDurations` | 96 | Estimated minutes per assignment type |
| `initialAssignments` | 109 | 10 pre-populated sample assignments |
| `subjectColors` | 202 | Color map per academic subject |
| `onboardingSteps` | 210 | Onboarding checklist items |

## State Management

No external state library. All state is `useState` inside `App` and passed as props.

### localStorage Keys

| Key | Type | Description |
|-----|------|-------------|
| `darkMode` | `"true"/"false"` | Dark mode preference |
| `preferencesCompleted` | boolean string | Onboarding step flag |
| `notificationsEnabled` | boolean string | Push notification status |
| `studyReminder` | string | Daily reminder time (HH:MM) |
| `dueReminder` | string | Due date reminder offset |
| `preferredSession` | string | `"morning"/"afternoon"/"evening"` |
| `userProfile` | JSON | User info (name, email, university, year) |
| `connectedServices` | JSON | LMS/calendar integrations |
| `settingsPreferences` | JSON | Settings modal state |

## Styling Conventions

- **Tailwind CSS v4** — uses `@import "tailwindcss"` in `index.css` (not `@tailwind` directives)
- **Dark mode** — toggled via `dark` class on `<html>` element; CSS variables defined in `index.css`
- **Transitions** — `transition-all duration-150` on interactive elements
- **Subject colors** — defined in `subjectColors` constant, applied inline or via className
- **No custom CSS classes** beyond what's in `App.css` (minimal) and `index.css` variables

## Code Conventions

- **Components:** PascalCase (`AssignmentCard`, `SettingsModal`)
- **Functions/variables:** camelCase (`getSuggestedTimes`, `weeklySchedule`)
- **Hooks:** `useState`, `useEffect`, `useCallback` — no custom hooks
- **JSX only** — no TypeScript (despite `@types/*` dev deps being present)
- **No routing** — single view state managed by boolean flags in `App`

## ESLint Rules

ESLint uses flat config (`eslint.config.js`). Key rules:
- `no-unused-vars`: warn, except variables starting with uppercase or `_`
- `react-hooks/rules-of-hooks`: error
- `react-hooks/exhaustive-deps`: warn
- `react-refresh/only-export-components`: warn

Run `npm run lint` before committing to catch issues.

## Push Notifications (Service Worker)

`/public/sw.js` handles push events:
- Displays notifications with **View** and **Dismiss** action buttons
- Vibration pattern enabled
- On click: focuses existing window or opens new tab to app URL
- Registered in `App.jsx` via `useEffect` on mount using `registerServiceWorker()`

## No Tests

There are currently **no tests** in this project. No test framework (Vitest, Jest) is configured. When adding tests, Vitest is the recommended choice given the Vite build setup.

## When Modifying This Codebase

1. **Adding a new component:** Add it to `App.jsx` following the existing pattern (functional component with hooks). Consider whether it warrants breaking out into a separate file if it exceeds ~100 lines.
2. **Adding state:** Add `useState` to `App` and pass as props, or add local state to the relevant component.
3. **Styling:** Use Tailwind utility classes. Add CSS variables to `index.css` for theme-aware colors.
4. **Dark mode support:** Always pair light/dark Tailwind classes (e.g., `bg-white dark:bg-gray-900`).
5. **Persistence:** Use `localStorage` for user preferences following the existing key naming convention.
6. **New assignments:** Add to `initialAssignments` array — each entry needs `id`, `title`, `subject`, `dueDate`, `description`, `priority`, `type`, `estimatedMinutes`, `completed`.

## Git Workflow

- Default branch: `master`
- Feature/AI branches follow the pattern: `claude/<description>-<id>`
- Remote: proxied through local gateway (not GitHub directly)

## Known Limitations

- All data is **hard-coded** — no backend API, no database persistence across sessions beyond localStorage
- `weeklySchedule` and initial assignments are specific to Noah (University of Bristol, Modern Languages)
- No tests exist
- No CI/CD pipeline configured
- README.md is the default Vite template (not project-specific)
