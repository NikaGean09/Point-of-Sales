flowchart TD
    A([Start main.py]) --> B[Initialize DB<br/>create tables, seed products and users]
    B --> C[Login screen]
    C -->|Forgot password| R[Reset password dialog]
    R -->|Valid username + recovery code| R2[Set new password<br/>issue new recovery code]
    R2 --> C
    R -->|Invalid| R3[Show error]
    R3 --> R
    C --> D{Valid login?}
    D -->|No| E[Show error] --> C
    D -->|Yes| F{User role}

    F -->|Cashier| G[Sales + History pages]
    F -->|Admin| H[Sales + History + Inventory pages]
    H --> H1[Recovery code button]
    H --> H2[Delete sale / Delete all history]
    H --> H3[Add / edit / delete products]
    H3 -->|product_changed event| S

    G --> S
    H --> S

    subgraph Checkout [Sales page: checkout]
        S[Add products to cart<br/>quantity + stock checked] --> T[Press Checkout]
        T --> U{Cart has items<br/>and enough received?}
        U -->|No| V[Show error] --> S
        U -->|Yes| W[Record sale<br/>deduct stock in one transaction]
        W --> X{Enough stock?}
        X -->|No| Y[Show error, refresh products<br/>publish stock_changed] --> S
        X -->|Yes| Z[Save receipt file]
        Z --> Z1[Clear cart<br/>publish stock_changed, sale_completed]
        Z1 --> Z2[Show receipt window]
    end

    Z1 -.->|updates| HI[History page refresh]
    Z1 -.->|updates| IN[Inventory page refresh]

    G --> L[Log out]
    H --> L
    L --> C
