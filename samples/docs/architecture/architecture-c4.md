---
amark-id: DOC-ARCH-C4
amark-kind: document
amark-generated-by: amark c4
amark-links:
  - documents:SYS-ANALYTICS
  - documents:SYS-CATALOG
  - documents:SYS-CRM
  - documents:SYS-DEVICE
  - documents:SYS-ERP
  - documents:SYS-FINANCE
  - documents:SYS-HR
  - documents:SYS-IDENTITY
  - documents:SYS-INTEGRATION
  - documents:SYS-INVENTORY
  - documents:SYS-LEARNING
  - documents:SYS-MARKETING
  - documents:SYS-OPS
  - documents:SYS-PAYMENTS
  - documents:SYS-PLATFORM
  - documents:SYS-PORTAL
  - documents:SYS-REPORTING
  - documents:SYS-RISK
  - documents:SYS-SALES
  - documents:SYS-SECURE
  - documents:SYS-SUPPORT
---

# C4 Architecture

Generated with Architecture Markup.

## Level 1 - System Context

```mermaid
C4Context
    title System Context
    System_Ext(EXT_ANALYTICS_PLATFORM, "EXT-ANALYTICS-PLATFORM", "External partner or SaaS integration.")
    System_Ext(EXT_CRM_API, "EXT-CRM-API", "External partner or SaaS integration.")
    System_Ext(EXT_EMAIL_SERVICE, "EXT-EMAIL-SERVICE", "External partner or SaaS integration.")
    System_Ext(EXT_TAX_API, "EXT-TAX-API", "External partner or SaaS integration.")
    System(SYS_ANALYTICS, "SYS-ANALYTICS", "Core business capability.")
    System(SYS_CATALOG, "SYS-CATALOG", "Core business capability.")
    System(SYS_CRM, "SYS-CRM", "Core business capability.")
    System(SYS_DEVICE, "SYS-DEVICE", "Core business capability.")
    System(SYS_ERP, "SYS-ERP", "Core business capability.")
    System(SYS_FINANCE, "SYS-FINANCE", "Core business capability.")
    System(SYS_HR, "SYS-HR", "Core business capability.")
    System(SYS_IDENTITY, "SYS-IDENTITY", "Core business capability.")
    System(SYS_INTEGRATION, "SYS-INTEGRATION", "Core business capability.")
    System(SYS_INVENTORY, "SYS-INVENTORY", "Core business capability.")
    System(SYS_LEARNING, "SYS-LEARNING", "Core business capability.")
    System(SYS_MARKETING, "SYS-MARKETING", "Core business capability.")
    System(SYS_OPS, "SYS-OPS", "Core business capability.")
    System(SYS_PAYMENTS, "SYS-PAYMENTS", "Core business capability.")
    System(SYS_PLATFORM, "SYS-PLATFORM", "Core business capability.")
    System(SYS_PORTAL, "SYS-PORTAL", "Core business capability.")
    System(SYS_REPORTING, "SYS-REPORTING", "Core business capability.")
    System(SYS_RISK, "SYS-RISK", "Core business capability.")
    System(SYS_SALES, "SYS-SALES", "Core business capability.")
    System(SYS_SECURE, "SYS-SECURE", "Core business capability.")
    System(SYS_SUPPORT, "SYS-SUPPORT", "Core business capability.")
    Rel(SYS_ANALYTICS, EXT_ANALYTICS_PLATFORM, "integrates with")
    Rel(SYS_ANALYTICS, SYS_REPORTING, "persists to")
    Rel(SYS_CRM, EXT_CRM_API, "integrates with")
    Rel(SYS_CRM, EXT_EMAIL_SERVICE, "integrates with")
    Rel(SYS_DEVICE, SYS_PLATFORM, "persists to")
    Rel(SYS_ERP, SYS_PAYMENTS, "integrates with, persists to")
    Rel(SYS_FINANCE, EXT_TAX_API, "integrates with")
    Rel(SYS_IDENTITY, SYS_RISK, "persists to")
    Rel(SYS_INTEGRATION, SYS_INVENTORY, "persists to")
    Rel(SYS_LEARNING, SYS_HR, "depends on")
    Rel(SYS_MARKETING, SYS_CRM, "depends on")
    Rel(SYS_OPS, SYS_HR, "depends on")
    Rel(SYS_PLATFORM, SYS_RISK, "persists to")
    Rel(SYS_PORTAL, SYS_CRM, "depends on")
    Rel(SYS_PORTAL, SYS_DEVICE, "depends on")
    Rel(SYS_REPORTING, SYS_ANALYTICS, "depends on")
    Rel(SYS_RISK, SYS_ANALYTICS, "persists to")
    Rel(SYS_SECURE, SYS_PLATFORM, "persists to")
    Rel(SYS_SUPPORT, SYS_REPORTING, "persists to")
```

## Level 2 - Containers (per system)

### SYS-ANALYTICS

```mermaid
C4Container
    title Containers - SYS-ANALYTICS
    System_Boundary(SYS_ANALYTICS, "SYS-ANALYTICS") {
        Container(BE_ANALYTICS, "BE-ANALYTICS", "backend", "Backend service that supports a system or application.")
        Container(BE_REPORTS, "BE-REPORTS", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_ANALYTICS, "DB-ANALYTICS", "database", "Data store used by backend or system.")
    }
    Container_Ext(BE_RISK, "BE-RISK", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_REPORTS, "DB-REPORTS", "database", "Data store used by backend or system.")
    System_Ext(EXT_ANALYTICS_PLATFORM, "EXT-ANALYTICS-PLATFORM", "External partner or SaaS integration.")
    Container_Ext(FE_DASHBOARD, "FE-DASHBOARD", "frontend", "User interface or experience layer.")
    Container_Ext(FE_PORTAL_ANALYTICS, "FE-PORTAL-ANALYTICS", "frontend", "Analytics frontend with dashboarding and alerts.")
    Container_Ext(FE_REPORTING, "FE-REPORTING", "frontend", "User interface or experience layer.")
    Rel(BE_ANALYTICS, EXT_ANALYTICS_PLATFORM, "integrates with")
    Rel(BE_ANALYTICS, DB_ANALYTICS, "persists to")
    Rel(BE_REPORTS, DB_REPORTS, "persists to")
    Rel(BE_RISK, DB_ANALYTICS, "persists to")
    Rel(FE_DASHBOARD, BE_REPORTS, "depends on")
    Rel(FE_PORTAL_ANALYTICS, BE_ANALYTICS, "depends on")
    Rel(FE_REPORTING, BE_ANALYTICS, "depends on")
```

### SYS-CATALOG

```mermaid
C4Container
    title Containers - SYS-CATALOG
    System_Boundary(SYS_CATALOG, "SYS-CATALOG") {
        Container(BE_CATALOG, "BE-CATALOG", "backend", "Backend service that supports a system or application.")
        Container(BE_PRODUCT, "BE-PRODUCT", "backend", "Backend service that supports a system or application.")
        Container(BE_SEARCH, "BE-SEARCH", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_PRODUCTS, "DB-PRODUCTS", "database", "Data store used by backend or system.")
    Rel(BE_CATALOG, DB_PRODUCTS, "persists to")
    Rel(BE_PRODUCT, DB_PRODUCTS, "persists to")
    Rel(BE_SEARCH, DB_PRODUCTS, "persists to")
```

### SYS-CRM

```mermaid
C4Container
    title Containers - SYS-CRM
    System_Boundary(SYS_CRM, "SYS-CRM") {
        Container(BE_CUSTOMERS, "BE-CUSTOMERS", "backend", "Backend service that supports a system or application.")
        Container(BE_EMAIL, "BE-EMAIL", "backend", "Backend service that supports a system or application.")
        Container(BE_LOYALTY, "BE-LOYALTY", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_CUSTOMERS, "DB-CUSTOMERS", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_LOGS, "DB-LOGS", "database", "Data store used by backend or system.")
    System_Ext(EXT_CRM_API, "EXT-CRM-API", "External partner or SaaS integration.")
    System_Ext(EXT_EMAIL_SERVICE, "EXT-EMAIL-SERVICE", "External partner or SaaS integration.")
    Container_Ext(FE_CUSTOMER, "FE-CUSTOMER", "frontend", "User interface or experience layer.")
    Container_Ext(FE_MARKETING, "FE-MARKETING", "frontend", "User interface or experience layer.")
    Rel(BE_CUSTOMERS, EXT_CRM_API, "integrates with")
    Rel(BE_CUSTOMERS, DB_CUSTOMERS, "persists to")
    Rel(BE_EMAIL, EXT_EMAIL_SERVICE, "integrates with")
    Rel(BE_EMAIL, DB_LOGS, "persists to")
    Rel(BE_LOYALTY, DB_CUSTOMERS, "persists to")
    Rel(FE_CUSTOMER, BE_CUSTOMERS, "depends on")
    Rel(FE_MARKETING, BE_EMAIL, "depends on")
```

### SYS-DEVICE

```mermaid
C4Container
    title Containers - SYS-DEVICE
    System_Boundary(SYS_DEVICE, "SYS-DEVICE") {
        Container(BE_API_GATEWAY, "BE-API-GATEWAY", "backend", "Backend service that supports a system or application.")
        Container(BE_DEVICE, "BE-DEVICE", "backend", "Backend service that supports a system or application.")
    }
    Container_Ext(BE_CONTACTS, "BE-CONTACTS", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    Container_Ext(FE_PORTAL, "FE-PORTAL", "frontend", "User interface or experience layer.")
    Rel(BE_API_GATEWAY, DB_SESSION, "persists to")
    Rel(BE_CONTACTS, BE_API_GATEWAY, "depends on")
    Rel(BE_DEVICE, DB_SESSION, "persists to")
    Rel(FE_PORTAL, BE_API_GATEWAY, "depends on")
```

### SYS-ERP

```mermaid
C4Container
    title Containers - SYS-ERP
    System_Boundary(SYS_ERP, "SYS-ERP") {
        Container(BE_ACCOUNTING, "BE-ACCOUNTING", "backend", "Backend service that supports a system or application.")
        Container(BE_BILLING, "BE-BILLING", "backend", "Backend service that supports a system or application.")
        Container(BE_INVOICING, "BE-INVOICING", "backend", "Backend service that supports a system or application.")
        Container(BE_PAYMENTS, "BE-PAYMENTS", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_BILLING, "DB-BILLING", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_INVOICING, "DB-INVOICING", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_PAYMENTS, "DB-PAYMENTS", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_PAYROLL, "DB-PAYROLL", "database", "Data store used by backend or system.")
    System_Ext(EXT_PAYMENT_PROVIDER, "EXT-PAYMENT-PROVIDER", "External partner or SaaS integration.")
    Rel(BE_ACCOUNTING, DB_PAYROLL, "persists to")
    Rel(BE_BILLING, DB_BILLING, "persists to")
    Rel(BE_INVOICING, DB_INVOICING, "persists to")
    Rel(BE_PAYMENTS, EXT_PAYMENT_PROVIDER, "integrates with")
    Rel(BE_PAYMENTS, DB_PAYMENTS, "persists to")
```

### SYS-FINANCE

```mermaid
C4Container
    title Containers - SYS-FINANCE
    System_Boundary(SYS_FINANCE, "SYS-FINANCE") {
        Container(BE_ACCOUNTING, "BE-ACCOUNTING", "backend", "Backend service that supports a system or application.")
        Container(BE_BILLING, "BE-BILLING", "backend", "Backend service that supports a system or application.")
        Container(BE_TAX, "BE-TAX", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_BILLING, "DB-BILLING", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_PAYROLL, "DB-PAYROLL", "database", "Data store used by backend or system.")
    System_Ext(EXT_TAX_API, "EXT-TAX-API", "External partner or SaaS integration.")
    Rel(BE_ACCOUNTING, DB_PAYROLL, "persists to")
    Rel(BE_BILLING, DB_BILLING, "persists to")
    Rel(BE_TAX, EXT_TAX_API, "integrates with")
```

### SYS-HR

```mermaid
C4Container
    title Containers - SYS-HR
    System_Boundary(SYS_HR, "SYS-HR") {
        Container(BE_EMPLOYEES, "BE-EMPLOYEES", "backend", "Backend service that supports a system or application.")
        Container(BE_HR, "BE-HR", "backend", "Backend service that supports a system or application.")
        Container(BE_RECRUITING, "BE-RECRUITING", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_EMPLOYEES, "DB-EMPLOYEES", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_HR, "DB-HR", "database", "Data store used by backend or system.")
    Container_Ext(FE_ADMIN, "FE-ADMIN", "frontend", "User interface or experience layer.")
    Container_Ext(FE_EMPLOYEE, "FE-EMPLOYEE", "frontend", "User interface or experience layer.")
    Rel(BE_EMPLOYEES, DB_EMPLOYEES, "persists to")
    Rel(BE_HR, DB_HR, "persists to")
    Rel(BE_RECRUITING, DB_HR, "persists to")
    Rel(FE_ADMIN, BE_HR, "depends on")
    Rel(FE_EMPLOYEE, BE_EMPLOYEES, "depends on")
```

### SYS-IDENTITY

```mermaid
C4Container
    title Containers - SYS-IDENTITY
    System_Boundary(SYS_IDENTITY, "SYS-IDENTITY") {
        Container(BE_AUTH, "BE-AUTH", "backend", "Backend service that supports a system or application.")
    }
    Container_Ext(CMP_ENTERPRISE_API, "CMP-ENTERPRISE-API", "backend", "Enterprise API gateway and orchestration backend.")
    ContainerDb_Ext(DB_SECURITY, "DB-SECURITY", "database", "Data store used by backend or system.")
    System_Ext(EXT_IDENTITY_PROVIDER, "EXT-IDENTITY-PROVIDER", "External partner or SaaS integration.")
    Rel(BE_AUTH, EXT_IDENTITY_PROVIDER, "integrates with")
    Rel(BE_AUTH, DB_SECURITY, "persists to")
    Rel(CMP_ENTERPRISE_API, EXT_IDENTITY_PROVIDER, "depends on")
```

### SYS-INTEGRATION

```mermaid
C4Container
    title Containers - SYS-INTEGRATION
    System_Boundary(SYS_INTEGRATION, "SYS-INTEGRATION") {
        Container(BE_API_GATEWAY, "BE-API-GATEWAY", "backend", "Backend service that supports a system or application.")
        Container(BE_EXPORT, "BE-EXPORT", "backend", "Backend service that supports a system or application.")
        Container(BE_IMPORT, "BE-IMPORT", "backend", "Backend service that supports a system or application.")
    }
    Container_Ext(BE_CONTACTS, "BE-CONTACTS", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_EXPORT, "DB-EXPORT", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_INVENTORY, "DB-INVENTORY", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    Container_Ext(FE_PORTAL, "FE-PORTAL", "frontend", "User interface or experience layer.")
    Rel(BE_API_GATEWAY, DB_SESSION, "persists to")
    Rel(BE_CONTACTS, BE_API_GATEWAY, "depends on")
    Rel(BE_EXPORT, DB_EXPORT, "persists to")
    Rel(BE_IMPORT, DB_INVENTORY, "persists to")
    Rel(FE_PORTAL, BE_API_GATEWAY, "depends on")
```

### SYS-INVENTORY

```mermaid
C4Container
    title Containers - SYS-INVENTORY
    System_Boundary(SYS_INVENTORY, "SYS-INVENTORY") {
        Container(BE_INVENTORY, "BE-INVENTORY", "backend", "Backend service that supports a system or application.")
        Container(BE_STOCK, "BE-STOCK", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_INVENTORY, "DB-INVENTORY", "database", "Data store used by backend or system.")
    }
    Container_Ext(BE_IMPORT, "BE-IMPORT", "backend", "Backend service that supports a system or application.")
    Rel(BE_IMPORT, DB_INVENTORY, "persists to")
    Rel(BE_INVENTORY, DB_INVENTORY, "persists to")
    Rel(BE_STOCK, DB_INVENTORY, "persists to")
```

### SYS-LEARNING

```mermaid
C4Container
    title Containers - SYS-LEARNING
    System_Boundary(SYS_LEARNING, "SYS-LEARNING") {
        Container(BE_REPORTS, "BE-REPORTS", "backend", "Backend service that supports a system or application.")
        Container(FE_EMPLOYEE, "FE-EMPLOYEE", "frontend", "User interface or experience layer.")
    }
    Container_Ext(BE_EMPLOYEES, "BE-EMPLOYEES", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_REPORTS, "DB-REPORTS", "database", "Data store used by backend or system.")
    Container_Ext(FE_DASHBOARD, "FE-DASHBOARD", "frontend", "User interface or experience layer.")
    Rel(BE_REPORTS, DB_REPORTS, "persists to")
    Rel(FE_DASHBOARD, BE_REPORTS, "depends on")
    Rel(FE_EMPLOYEE, BE_EMPLOYEES, "depends on")
```

### SYS-MARKETING

```mermaid
C4Container
    title Containers - SYS-MARKETING
    System_Boundary(SYS_MARKETING, "SYS-MARKETING") {
        Container(BE_EMAIL, "BE-EMAIL", "backend", "Backend service that supports a system or application.")
        Container(BE_LOYALTY, "BE-LOYALTY", "backend", "Backend service that supports a system or application.")
        Container(FE_MARKETING, "FE-MARKETING", "frontend", "User interface or experience layer.")
    }
    ContainerDb_Ext(DB_CUSTOMERS, "DB-CUSTOMERS", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_LOGS, "DB-LOGS", "database", "Data store used by backend or system.")
    System_Ext(EXT_EMAIL_SERVICE, "EXT-EMAIL-SERVICE", "External partner or SaaS integration.")
    Rel(BE_EMAIL, EXT_EMAIL_SERVICE, "integrates with")
    Rel(BE_EMAIL, DB_LOGS, "persists to")
    Rel(BE_LOYALTY, DB_CUSTOMERS, "persists to")
    Rel(FE_MARKETING, BE_EMAIL, "depends on")
```

### SYS-OPS

```mermaid
C4Container
    title Containers - SYS-OPS
    System_Boundary(SYS_OPS, "SYS-OPS") {
        Container(BE_LOGGING, "BE-LOGGING", "backend", "Backend service that supports a system or application.")
        Container(BE_MONITORING, "BE-MONITORING", "backend", "Backend service that supports a system or application.")
        Container(FE_ADMIN, "FE-ADMIN", "frontend", "User interface or experience layer.")
    }
    Container_Ext(BE_HR, "BE-HR", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_LOGS, "DB-LOGS", "database", "Data store used by backend or system.")
    Rel(BE_LOGGING, DB_LOGS, "persists to")
    Rel(BE_MONITORING, DB_LOGS, "persists to")
    Rel(FE_ADMIN, BE_HR, "depends on")
```

### SYS-PAYMENTS

```mermaid
C4Container
    title Containers - SYS-PAYMENTS
    System_Boundary(SYS_PAYMENTS, "SYS-PAYMENTS") {
        Container(BE_PAYMENTS, "BE-PAYMENTS", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_PAYMENTS, "DB-PAYMENTS", "database", "Data store used by backend or system.")
    }
    System_Ext(EXT_PAYMENT_PROVIDER, "EXT-PAYMENT-PROVIDER", "External partner or SaaS integration.")
    Rel(BE_PAYMENTS, EXT_PAYMENT_PROVIDER, "integrates with")
    Rel(BE_PAYMENTS, DB_PAYMENTS, "persists to")
```

### SYS-PLATFORM

```mermaid
C4Container
    title Containers - SYS-PLATFORM
    System_Boundary(SYS_PLATFORM, "SYS-PLATFORM") {
        Container(BE_API_GATEWAY, "BE-API-GATEWAY", "backend", "Backend service that supports a system or application.")
        Container(BE_SECURITY, "BE-SECURITY", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    }
    Container_Ext(BE_CONTACTS, "BE-CONTACTS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_DEVICE, "BE-DEVICE", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_SESSION, "BE-SESSION", "backend", "Backend service that supports a system or application.")
    Container_Ext(CMP_ENTERPRISE_API, "CMP-ENTERPRISE-API", "backend", "Enterprise API gateway and orchestration backend.")
    ContainerDb_Ext(DB_SECURITY, "DB-SECURITY", "database", "Data store used by backend or system.")
    Container_Ext(FE_PORTAL, "FE-PORTAL", "frontend", "User interface or experience layer.")
    Rel(BE_API_GATEWAY, DB_SESSION, "persists to")
    Rel(BE_CONTACTS, BE_API_GATEWAY, "depends on")
    Rel(BE_DEVICE, DB_SESSION, "persists to")
    Rel(BE_SECURITY, DB_SECURITY, "persists to")
    Rel(BE_SESSION, DB_SESSION, "persists to")
    Rel(CMP_ENTERPRISE_API, DB_SESSION, "depends on")
    Rel(FE_PORTAL, BE_API_GATEWAY, "depends on")
```

### SYS-PORTAL

```mermaid
C4Container
    title Containers - SYS-PORTAL
    System_Boundary(SYS_PORTAL, "SYS-PORTAL") {
        Container(BE_API_GATEWAY, "BE-API-GATEWAY", "backend", "Backend service that supports a system or application.")
        Container(FE_CUSTOMER, "FE-CUSTOMER", "frontend", "User interface or experience layer.")
        Container(FE_PORTAL, "FE-PORTAL", "frontend", "User interface or experience layer.")
    }
    Container_Ext(BE_CONTACTS, "BE-CONTACTS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_CUSTOMERS, "BE-CUSTOMERS", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    Rel(BE_API_GATEWAY, DB_SESSION, "persists to")
    Rel(BE_CONTACTS, BE_API_GATEWAY, "depends on")
    Rel(FE_CUSTOMER, BE_CUSTOMERS, "depends on")
    Rel(FE_PORTAL, BE_API_GATEWAY, "depends on")
```

### SYS-REPORTING

```mermaid
C4Container
    title Containers - SYS-REPORTING
    System_Boundary(SYS_REPORTING, "SYS-REPORTING") {
        Container(BE_REPORTS, "BE-REPORTS", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_REPORTS, "DB-REPORTS", "database", "Data store used by backend or system.")
        Container(FE_REPORTING, "FE-REPORTING", "frontend", "User interface or experience layer.")
    }
    Container_Ext(BE_ANALYTICS, "BE-ANALYTICS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_FEEDBACK, "BE-FEEDBACK", "backend", "Backend service that supports a system or application.")
    Container_Ext(FE_DASHBOARD, "FE-DASHBOARD", "frontend", "User interface or experience layer.")
    Rel(BE_FEEDBACK, DB_REPORTS, "persists to")
    Rel(BE_REPORTS, DB_REPORTS, "persists to")
    Rel(FE_DASHBOARD, BE_REPORTS, "depends on")
    Rel(FE_REPORTING, BE_ANALYTICS, "depends on")
```

### SYS-RISK

```mermaid
C4Container
    title Containers - SYS-RISK
    System_Boundary(SYS_RISK, "SYS-RISK") {
        Container(BE_ANALYTICS, "BE-ANALYTICS", "backend", "Backend service that supports a system or application.")
        Container(BE_RISK, "BE-RISK", "backend", "Backend service that supports a system or application.")
        ContainerDb(DB_SECURITY, "DB-SECURITY", "database", "Data store used by backend or system.")
    }
    Container_Ext(BE_AUTH, "BE-AUTH", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_SECURITY, "BE-SECURITY", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_ANALYTICS, "DB-ANALYTICS", "database", "Data store used by backend or system.")
    System_Ext(EXT_ANALYTICS_PLATFORM, "EXT-ANALYTICS-PLATFORM", "External partner or SaaS integration.")
    Container_Ext(FE_PORTAL_ANALYTICS, "FE-PORTAL-ANALYTICS", "frontend", "Analytics frontend with dashboarding and alerts.")
    Container_Ext(FE_REPORTING, "FE-REPORTING", "frontend", "User interface or experience layer.")
    Rel(BE_ANALYTICS, EXT_ANALYTICS_PLATFORM, "integrates with")
    Rel(BE_ANALYTICS, DB_ANALYTICS, "persists to")
    Rel(BE_AUTH, DB_SECURITY, "persists to")
    Rel(BE_RISK, DB_ANALYTICS, "persists to")
    Rel(BE_SECURITY, DB_SECURITY, "persists to")
    Rel(FE_PORTAL_ANALYTICS, BE_ANALYTICS, "depends on")
    Rel(FE_REPORTING, BE_ANALYTICS, "depends on")
```

### SYS-SALES

```mermaid
C4Container
    title Containers - SYS-SALES
    System_Boundary(SYS_SALES, "SYS-SALES") {
        Container(BE_ORDERS, "BE-ORDERS", "backend", "Backend service that supports a system or application.")
        Container(BE_PAYMENTS, "BE-PAYMENTS", "backend", "Backend service that supports a system or application.")
        Container(FE_SALES, "FE-SALES", "frontend", "User interface or experience layer.")
    }
    ContainerDb_Ext(DB_ORDERS, "DB-ORDERS", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_PAYMENTS, "DB-PAYMENTS", "database", "Data store used by backend or system.")
    System_Ext(EXT_PAYMENT_PROVIDER, "EXT-PAYMENT-PROVIDER", "External partner or SaaS integration.")
    Container_Ext(FE_MOBILE, "FE-MOBILE", "frontend", "User interface or experience layer.")
    Rel(BE_ORDERS, DB_ORDERS, "persists to")
    Rel(BE_PAYMENTS, EXT_PAYMENT_PROVIDER, "integrates with")
    Rel(BE_PAYMENTS, DB_PAYMENTS, "persists to")
    Rel(FE_MOBILE, BE_ORDERS, "depends on")
    Rel(FE_SALES, BE_ORDERS, "depends on")
```

### SYS-SECURE

```mermaid
C4Container
    title Containers - SYS-SECURE
    System_Boundary(SYS_SECURE, "SYS-SECURE") {
        Container(BE_AUTH, "BE-AUTH", "backend", "Backend service that supports a system or application.")
        Container(BE_SECURITY, "BE-SECURITY", "backend", "Backend service that supports a system or application.")
        Container(BE_SESSION, "BE-SESSION", "backend", "Backend service that supports a system or application.")
    }
    ContainerDb_Ext(DB_SECURITY, "DB-SECURITY", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    System_Ext(EXT_IDENTITY_PROVIDER, "EXT-IDENTITY-PROVIDER", "External partner or SaaS integration.")
    Rel(BE_AUTH, EXT_IDENTITY_PROVIDER, "integrates with")
    Rel(BE_AUTH, DB_SECURITY, "persists to")
    Rel(BE_SECURITY, DB_SECURITY, "persists to")
    Rel(BE_SESSION, DB_SESSION, "persists to")
```

### SYS-SUPPORT

```mermaid
C4Container
    title Containers - SYS-SUPPORT
    System_Boundary(SYS_SUPPORT, "SYS-SUPPORT") {
        Container(BE_EMAIL, "BE-EMAIL", "backend", "Backend service that supports a system or application.")
        Container(BE_FEEDBACK, "BE-FEEDBACK", "backend", "Backend service that supports a system or application.")
        Container(FE_SUPPORT, "FE-SUPPORT", "frontend", "User interface or experience layer.")
    }
    ContainerDb_Ext(DB_LOGS, "DB-LOGS", "database", "Data store used by backend or system.")
    ContainerDb_Ext(DB_REPORTS, "DB-REPORTS", "database", "Data store used by backend or system.")
    System_Ext(EXT_EMAIL_SERVICE, "EXT-EMAIL-SERVICE", "External partner or SaaS integration.")
    Container_Ext(FE_MARKETING, "FE-MARKETING", "frontend", "User interface or experience layer.")
    Rel(BE_EMAIL, EXT_EMAIL_SERVICE, "integrates with")
    Rel(BE_EMAIL, DB_LOGS, "persists to")
    Rel(BE_FEEDBACK, DB_REPORTS, "persists to")
    Rel(FE_MARKETING, BE_EMAIL, "depends on")
    Rel(FE_SUPPORT, BE_FEEDBACK, "depends on")
```

### Unassigned

```mermaid
C4Container
    title Containers - Unassigned
    System_Boundary(_UNASSIGNED, "Unassigned") {
        Container(BE_CONTACTS, "BE-CONTACTS", "backend", "Backend service that supports a system or application.")
        Container(BE_MARKETING, "BE-MARKETING", "backend", "Backend service that supports a system or application.")
        Container(BE_PRICING, "BE-PRICING", "backend", "Backend service that supports a system or application.")
        Container(BE_RETURNS, "BE-RETURNS", "backend", "Backend service that supports a system or application.")
        Container(BE_SHIPPING, "BE-SHIPPING", "backend", "Backend service that supports a system or application.")
        Container(CMP_ENTERPRISE_API, "CMP-ENTERPRISE-API", "backend", "Enterprise API gateway and orchestration backend.")
        ContainerDb(DB_BILLING, "DB-BILLING", "database", "Data store used by backend or system.")
        ContainerDb(DB_CUSTOMERS, "DB-CUSTOMERS", "database", "Data store used by backend or system.")
        ContainerDb(DB_EMPLOYEES, "DB-EMPLOYEES", "database", "Data store used by backend or system.")
        ContainerDb(DB_EXPORT, "DB-EXPORT", "database", "Data store used by backend or system.")
        ContainerDb(DB_HR, "DB-HR", "database", "Data store used by backend or system.")
        ContainerDb(DB_INVOICING, "DB-INVOICING", "database", "Data store used by backend or system.")
        ContainerDb(DB_LOGS, "DB-LOGS", "database", "Data store used by backend or system.")
        ContainerDb(DB_MARKETING, "DB-MARKETING", "database", "Data store used by backend or system.")
        ContainerDb(DB_ORDERS, "DB-ORDERS", "database", "Data store used by backend or system.")
        ContainerDb(DB_PAYROLL, "DB-PAYROLL", "database", "Data store used by backend or system.")
        ContainerDb(DB_PRICING, "DB-PRICING", "database", "Data store used by backend or system.")
        ContainerDb(DB_PRODUCT_REFERENCE, "DB-PRODUCT-REFERENCE", "database", "Data store used by backend or system.")
        ContainerDb(DB_PRODUCTS, "DB-PRODUCTS", "database", "Data store used by backend or system.")
        ContainerDb(DB_RETAIL, "DB-RETAIL", "database", "Data store used by backend or system.")
        ContainerDb(DB_SALES, "DB-SALES", "database", "Data store used by backend or system.")
        ContainerDb(DB_SHIPPING, "DB-SHIPPING", "database", "Data store used by backend or system.")
        ContainerDb(DB_TAX, "DB-TAX", "database", "Data store used by backend or system.")
        Container(FE_DASHBOARD, "FE-DASHBOARD", "frontend", "User interface or experience layer.")
        Container(FE_MOBILE, "FE-MOBILE", "frontend", "User interface or experience layer.")
        Container(FE_PORTAL_ANALYTICS, "FE-PORTAL-ANALYTICS", "frontend", "Analytics frontend with dashboarding and alerts.")
    }
    Container_Ext(BE_ACCOUNTING, "BE-ACCOUNTING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_ANALYTICS, "BE-ANALYTICS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_API_GATEWAY, "BE-API-GATEWAY", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_BILLING, "BE-BILLING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_CATALOG, "BE-CATALOG", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_CUSTOMERS, "BE-CUSTOMERS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_EMAIL, "BE-EMAIL", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_EMPLOYEES, "BE-EMPLOYEES", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_EXPORT, "BE-EXPORT", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_HR, "BE-HR", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_INVOICING, "BE-INVOICING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_LOGGING, "BE-LOGGING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_LOYALTY, "BE-LOYALTY", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_MONITORING, "BE-MONITORING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_ORDERS, "BE-ORDERS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_PRODUCT, "BE-PRODUCT", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_RECRUITING, "BE-RECRUITING", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_REPORTS, "BE-REPORTS", "backend", "Backend service that supports a system or application.")
    Container_Ext(BE_SEARCH, "BE-SEARCH", "backend", "Backend service that supports a system or application.")
    ContainerDb_Ext(DB_SESSION, "DB-SESSION", "database", "Data store used by backend or system.")
    System_Ext(EXT_ANALYTICS_PLATFORM, "EXT-ANALYTICS-PLATFORM", "External partner or SaaS integration.")
    System_Ext(EXT_IDENTITY_PROVIDER, "EXT-IDENTITY-PROVIDER", "External partner or SaaS integration.")
    System_Ext(EXT_MOBILE_PUSH, "EXT-MOBILE-PUSH", "External partner or SaaS integration.")
    System_Ext(EXT_SHIPPER, "EXT-SHIPPER", "External partner or SaaS integration.")
    Rel(BE_ACCOUNTING, DB_PAYROLL, "persists to")
    Rel(BE_BILLING, DB_BILLING, "persists to")
    Rel(BE_CATALOG, DB_PRODUCTS, "persists to")
    Rel(BE_CONTACTS, BE_API_GATEWAY, "depends on")
    Rel(BE_CUSTOMERS, DB_CUSTOMERS, "persists to")
    Rel(BE_EMAIL, DB_LOGS, "persists to")
    Rel(BE_EMPLOYEES, DB_EMPLOYEES, "persists to")
    Rel(BE_EXPORT, DB_EXPORT, "persists to")
    Rel(BE_HR, DB_HR, "persists to")
    Rel(BE_INVOICING, DB_INVOICING, "persists to")
    Rel(BE_LOGGING, DB_LOGS, "persists to")
    Rel(BE_LOYALTY, DB_CUSTOMERS, "persists to")
    Rel(BE_MARKETING, EXT_MOBILE_PUSH, "integrates with")
    Rel(BE_MONITORING, DB_LOGS, "persists to")
    Rel(BE_ORDERS, DB_ORDERS, "persists to")
    Rel(BE_PRICING, DB_PRICING, "persists to")
    Rel(BE_PRODUCT, DB_PRODUCTS, "persists to")
    Rel(BE_RECRUITING, DB_HR, "persists to")
    Rel(BE_RETURNS, DB_ORDERS, "persists to")
    Rel(BE_SEARCH, DB_PRODUCTS, "persists to")
    Rel(BE_SHIPPING, EXT_SHIPPER, "integrates with")
    Rel(BE_SHIPPING, DB_SHIPPING, "persists to")
    Rel(CMP_ENTERPRISE_API, DB_SESSION, "depends on")
    Rel(CMP_ENTERPRISE_API, EXT_IDENTITY_PROVIDER, "depends on")
    Rel(FE_DASHBOARD, BE_REPORTS, "depends on")
    Rel(FE_MOBILE, BE_ORDERS, "depends on")
    Rel(FE_PORTAL_ANALYTICS, BE_ANALYTICS, "depends on")
    Rel(FE_PORTAL_ANALYTICS, EXT_ANALYTICS_PLATFORM, "depends on")
```

## Artifact index

| id | kind | owner | lifecycle | source |
| -- | ---- | ----- | --------- | ------ |
| BE-ACCOUNTING | backend |  |  | backends/be-accounting.md |
| BE-ANALYTICS | backend |  |  | backends/be-analytics.md |
| BE-API-GATEWAY | backend |  |  | backends/be-api-gateway.md |
| BE-AUTH | backend |  |  | backends/be-auth.md |
| BE-BILLING | backend |  |  | backends/be-billing.md |
| BE-CATALOG | backend |  |  | backends/be-catalog.md |
| BE-CONTACTS | backend |  |  | backends/be-contacts.md |
| BE-CUSTOMERS | backend |  |  | backends/be-customers.md |
| BE-DEVICE | backend |  |  | backends/be-device.md |
| BE-EMAIL | backend |  |  | backends/be-email.md |
| BE-EMPLOYEES | backend |  |  | backends/be-employees.md |
| BE-EXPORT | backend |  |  | backends/be-export.md |
| BE-FEEDBACK | backend |  |  | backends/be-feedback.md |
| BE-HR | backend |  |  | backends/be-hr.md |
| BE-IMPORT | backend |  |  | backends/be-import.md |
| BE-INVENTORY | backend |  |  | backends/be-inventory.md |
| BE-INVOICING | backend |  |  | backends/be-invoicing.md |
| BE-LOGGING | backend |  |  | backends/be-logging.md |
| BE-LOYALTY | backend |  |  | backends/be-loyalty.md |
| BE-MARKETING | backend |  |  | backends/be-marketing.md |
| BE-MONITORING | backend |  |  | backends/be-monitoring.md |
| BE-ORDERS | backend |  |  | backends/be-orders.md |
| BE-PAYMENTS | backend |  |  | backends/be-payments.md |
| BE-PRICING | backend |  |  | backends/be-pricing.md |
| BE-PRODUCT | backend |  |  | backends/be-product.md |
| BE-RECRUITING | backend |  |  | backends/be-recruiting.md |
| BE-REPORTS | backend |  |  | backends/be-reports.md |
| BE-RETURNS | backend |  |  | backends/be-returns.md |
| BE-RISK | backend |  |  | backends/be-risk.md |
| BE-SEARCH | backend |  |  | backends/be-search.md |
| BE-SECURITY | backend |  |  | backends/be-security.md |
| BE-SESSION | backend |  |  | backends/be-session.md |
| BE-SHIPPING | backend |  |  | backends/be-shipping.md |
| BE-STOCK | backend |  |  | backends/be-stock.md |
| BE-TAX | backend |  |  | backends/be-tax.md |
| CMP-ENTERPRISE-API | backend |  |  | backends/cmp-enterprise-api.md |
| DB-ANALYTICS | database |  |  | databases/db-analytics.md |
| DB-BILLING | database |  |  | databases/db-billing.md |
| DB-CUSTOMERS | database |  |  | databases/db-customers.md |
| DB-EMPLOYEES | database |  |  | databases/db-employees.md |
| DB-EXPORT | database |  |  | databases/db-export.md |
| DB-HR | database |  |  | databases/db-hr.md |
| DB-INVENTORY | database |  |  | databases/db-inventory.md |
| DB-INVOICING | database |  |  | databases/db-invoicing.md |
| DB-LOGS | database |  |  | databases/db-logs.md |
| DB-MARKETING | database |  |  | databases/db-marketing.md |
| DB-ORDERS | database |  |  | databases/db-orders.md |
| DB-PAYMENTS | database |  |  | databases/db-payments.md |
| DB-PAYROLL | database |  |  | databases/db-payroll.md |
| DB-PRICING | database |  |  | databases/db-pricing.md |
| DB-PRODUCT-REFERENCE | database |  |  | databases/db-product-reference.md |
| DB-PRODUCTS | database |  |  | databases/db-products.md |
| DB-REPORTS | database |  |  | databases/db-reports.md |
| DB-RETAIL | database |  |  | databases/db-retail.md |
| DB-SALES | database |  |  | databases/db-sales.md |
| DB-SECURITY | database |  |  | databases/db-security.md |
| DB-SESSION | database |  |  | databases/db-session.md |
| DB-SHIPPING | database |  |  | databases/db-shipping.md |
| DB-TAX | database |  |  | databases/db-tax.md |
| EXT-ANALYTICS-PLATFORM | external |  |  | externals/ext-analytics-platform.md |
| EXT-CRM-API | external |  |  | externals/ext-crm-api.md |
| EXT-EMAIL-SERVICE | external |  |  | externals/ext-email-service.md |
| EXT-FOREX | external |  |  | externals/ext-forex.md |
| EXT-IDENTITY-PROVIDER | external |  |  | externals/ext-identity-provider.md |
| EXT-LOAN-PROVIDER | external |  |  | externals/ext-loan-provider.md |
| EXT-MOBILE-PUSH | external |  |  | externals/ext-mobile-push.md |
| EXT-PAYMENT-PROVIDER | external |  |  | externals/ext-payment-provider.md |
| EXT-SHIPPER | external |  |  | externals/ext-shipper.md |
| EXT-TAX-API | external |  |  | externals/ext-tax-api.md |
| FE-ADMIN | frontend |  |  | frontends/fe-admin.md |
| FE-CUSTOMER | frontend |  |  | frontends/fe-customer.md |
| FE-DASHBOARD | frontend |  |  | frontends/fe-dashboard.md |
| FE-EMPLOYEE | frontend |  |  | frontends/fe-employee.md |
| FE-MARKETING | frontend |  |  | frontends/fe-marketing.md |
| FE-MOBILE | frontend |  |  | frontends/fe-mobile.md |
| FE-PORTAL | frontend |  |  | frontends/fe-portal.md |
| FE-PORTAL-ANALYTICS | frontend |  |  | frontends/fe-portal-analytics.md |
| FE-REPORTING | frontend |  |  | frontends/fe-reporting.md |
| FE-SALES | frontend |  |  | frontends/fe-sales.md |
| FE-SUPPORT | frontend |  |  | frontends/fe-support.md |
| SYS-ANALYTICS | system |  |  | systems/sys-analytics.md |
| SYS-CATALOG | system |  |  | systems/sys-catalog.md |
| SYS-CRM | system |  |  | systems/sys-crm.md |
| SYS-DEVICE | system |  |  | systems/sys-device.md |
| SYS-ERP | system |  |  | systems/sys-erp.md |
| SYS-FINANCE | system |  |  | systems/sys-finance.md |
| SYS-HR | system |  |  | systems/sys-hr.md |
| SYS-IDENTITY | system |  |  | systems/sys-identity.md |
| SYS-INTEGRATION | system |  |  | systems/sys-integration.md |
| SYS-INVENTORY | system |  |  | systems/sys-inventory.md |
| SYS-LEARNING | system |  |  | systems/sys-learning.md |
| SYS-MARKETING | system |  |  | systems/sys-marketing.md |
| SYS-OPS | system |  |  | systems/sys-ops.md |
| SYS-PAYMENTS | system |  |  | systems/sys-payments.md |
| SYS-PLATFORM | system |  |  | systems/sys-platform.md |
| SYS-PORTAL | system |  |  | systems/sys-portal.md |
| SYS-REPORTING | system |  |  | systems/sys-reporting.md |
| SYS-RISK | system |  |  | systems/sys-risk.md |
| SYS-SALES | system |  |  | systems/sys-sales.md |
| SYS-SECURE | system |  |  | systems/sys-secure.md |
| SYS-SUPPORT | system |  |  | systems/sys-support.md |
