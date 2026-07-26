# CRM Search Engine Documentation

This document describes the search architecture, inverted index matching, ranking system, and multi-tenant isolation within the CRM Bounded Context.

## 1. Search Engine Overview

The CRM Search Engine provides high-performance search capabilities over Leads, Opportunities, and Enquiries. Rather than relying on simple SQL `LIKE` queries, it utilizes an indexing database pattern.

```
       [Input Search Query]
                │
                ▼
      [Query Normalization] (Lowercase, Strip Punctuation)
                │
                ▼
     [Inverted Index Lookup] ──────► [Rank / Score Results]
                │
                ▼
   [Multi-Tenant Filter Engine] ───► [Isolated Return Payload]
```

## 2. Inverted Index Design

A search index table (`crm_search_inverted_index`) stores token-to-entity mappings:

```sql
CREATE TABLE crm_search_inverted_index (
    token VARCHAR(64) NOT NULL,
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(36) NOT NULL,
    tenant_id VARCHAR(36) NOT NULL,
    weight FLOAT DEFAULT 1.0,
    PRIMARY KEY (token, entity_type, entity_id, tenant_id)
);
```

* **Index Updates**: The index is updated in real-time. Whenever a Lead, Opportunity, or Enquiry is created or modified, the text fields (name, email, notes) are tokenized and written to the inverted index table.
* **Query Match**: Queries are split into tokens. The database matches matching tokens and ranks entities based on matching term frequencies and token weights (e.g., matching a Lead's `email` has higher weight than matching `notes`).

## 3. Multi-Tenant Isolation

To prevent data leaks, all search queries MUST supply a `tenant_id` from the authenticated request context.

* The query contains a strict `tenant_id = :tenant_id` filter.
* The database database-level index is partition-aligned, ensuring that lookups never scan rows of other tenants.
* Cross-tenant search queries are rejected at the presentation gateway layer.
