---
tags: [reference, diagrams]
---

# Architecture Diagrams

## Layer Dependencies

```mermaid
graph TB
    subgraph "Organisms (Interfaces)"
        HTTP[HTTP API]
        CLI[CLI]
        MCP[MCP Server]
    end
    
    subgraph "Molecules (Orchestration)"
        API[API Facades<br/>+ Permissions]
        WF[Workflows<br/>Multi-Feature]
    end
    
    subgraph "Features (Domains)"
        METRICS[Metrics]
        TABLES[Tables]
        LINEAGE[Lineage]
        USERS[Users]
    end
    
    subgraph "Atoms (Foundation)"
        AUTH[Auth]
        DB[Database]
        INT[Integrations]
        VALID[Validators]
    end
    
    HTTP --> API
    CLI --> API
    MCP --> API
    
    API --> METRICS
    API --> TABLES
    WF --> METRICS
    WF --> TABLES
    WF --> LINEAGE
    
    METRICS --> AUTH
    METRICS --> DB
    TABLES --> DB
    LINEAGE --> INT
    USERS --> AUTH
    
    style API fill:#4A90E2
    style WF fill:#4A90E2
    style METRICS fill:#48BB78
    style TABLES fill:#48BB78
    style AUTH fill:#ED8936
    style DB fill:#ED8936
```

## Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant HTTP as HTTP Endpoint
    participant API as API Facade
    participant Service as Feature Service
    participant DB as Database
    
    Client->>HTTP: GET /metrics/123
    HTTP->>HTTP: Validate params
    HTTP->>API: get_metric(id, user)
    API->>API: Check permissions
    API->>Service: get_metric(db, id)
    Service->>DB: SELECT * FROM metrics
    DB-->>Service: Metric data
    Service-->>API: Metric object
    API-->>HTTP: MetricResponse
    HTTP-->>Client: JSON response
```

## Feature Module Structure

```mermaid
graph LR
    subgraph "Feature Module"
        M[models.py]
        S[service.py]
        
        subgraph "schemas/"
            I[input.py]
            IN[internal.py]
            O[output.py]
            SP[specialized.py]
        end
    end
    
    M --> S
    I --> S
    S --> IN
    S --> O
    S --> SP
    
    style S fill:#4A90E2
```

## Sync Workflow

```mermaid
graph TD
    A[Start Sync] --> B{DBT API}
    B --> C[Fetch Projects]
    B --> D[Fetch Metrics]
    B --> E[Fetch Models]
    
    C --> F[Store in DB]
    D --> F
    E --> F
    
    F --> G{Looker API}
    G --> H[Fetch Dashboards]
    G --> I[Fetch Usage]
    
    H --> J[Match Metrics]
    I --> J
    
    J --> K[Update Search Index]
    K --> L[Build Lineage Graph]
    L --> M[Complete]
    
    style A fill:#48BB78
    style M fill:#48BB78
```

## Event Flow

```mermaid
graph LR
    subgraph "Feature A"
        S1[Service] --> E1((Event))
    end
    
    subgraph "Event Bus"
        EB[Event Bus]
    end
    
    subgraph "Feature B"
        H1[Handler]
    end
    
    subgraph "Feature C"
        H2[Handler]
    end
    
    E1 --> EB
    EB --> H1
    EB --> H2
    
    style EB fill:#9F7AEA
```