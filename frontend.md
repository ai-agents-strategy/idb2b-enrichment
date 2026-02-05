frontend/
├── src/
│   ├── app/                 # app-level setup
│   │   ├── queryClient.ts
│   │   └── router.tsx
│   │
│   ├── api/                 # API layer (FastAPI)
│   │   ├── client.ts
│   │   ├── projects.ts
│   │   ├── leads.ts
│   │   └── outreach.ts
│   │
│   ├── features/            # domain-based UI
│   │   ├── projects/
│   │   │   └── ProjectList.tsx
│   │   │
│   │   ├── leads/
│   │   │   ├── LeadTable.tsx      # 🔥 core
│   │   │   ├── columns.ts
│   │   │   ├── actions.ts
│   │   │   └── hooks.ts
│   │   │
│   │   └── enrichment/
│   │       └── EnrichmentButton.tsx
│   │
│   ├── components/
│   │   ├── Table/
│   │   │   ├── DataTable.tsx
│   │   │   ├── ColumnToggle.tsx
│   │   │   └── RowActions.tsx
│   │   │
│   │   ├── StatusBadge.tsx
│   │   └── Loader.tsx
│   │
│   ├── layouts/
│   │   └── DashboardLayout.tsx
│   │
│   ├── pages/
│   │   ├── Dashboard.tsx
│   │   └── ProjectLeads.tsx
│   │
│   ├── types/
│   │   └── lead.ts
│   │
│   ├── utils/
│   │   └── format.ts
│   │
│   ├── main.tsx
│   └── index.css
│
├── tailwind.config.ts
├── tsconfig.json
└── vite.config.ts
