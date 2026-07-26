# Campaign Engine Documentation

This document describes the design and flow of the Marketing Campaign Engine used within the CRM domain to engage leads.

## 1. Engine Architecture

The Campaign Engine handles target audience segmentation, delivery scheduling, and campaign analytics metric aggregation.

```
                  ┌──────────────────────┐
                  │   Campaign Engine    │
                  └──────────┬───────────┘
                             │
       ┌─────────────────────┼─────────────────────┐
       ▼                     ▼                     ▼
  [Segmentation]        [Delivery]            [Analytics]
  Build audience      Send out emails /     Track Open, Click,
  segments dynamically  SMS via provider     and Conversion Rates
```

## 2. Dynamic Audience Segmentation

The engine supports dynamic SQL-based segmentation filters to build target lists:

* **Segment Rules**: Defined as JSON schemas (e.g., leads from `website` source, status `qualified`, created within the last 30 days).
* **Evaluation**: Prior to campaign execution, the segmentation processor queries the active Lead directory to compile the target recipient list, preserving tenant isolation constraints.

## 3. Delivery Stages & State Machine

A Campaign progress lifecycle:

* **Draft**: The campaign is being configured.
* **Scheduled**: The start time is set; waiting for trigger.
* **Running**: Dispatches batches of messages.
* **Completed**: All messages sent.
* **Cancelled**: Execution aborted.

Every delivery action logs to a delivery detail table, keeping track of dispatch status, delivery errors, and response metrics.
