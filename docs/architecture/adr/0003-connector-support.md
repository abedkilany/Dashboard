# ADR-0003: Publish an explicit connector capability matrix

**Status:** Deferred (initial engine set not selected)

## Context

The product objective names a progressive universal connector architecture, but actual engine coverage depends on customer requirements, vendor drivers, supported authentication modes, versions, and required metadata/query capabilities. No representative engine inventory is available in this assignment.

## Decision

**Deferred.** Define a connector adapter interface with an explicit per-engine capability declaration. Before implementation claims support, publish a reviewed matrix naming engine/version, authentication mode, read-only setup, discovery scope, query features, incremental sync capabilities, known limitations, and verification evidence. Do not claim universal connectivity or identical behavior across adapters.

## Consequences

Workflows must degrade safely when an adapter lacks a required capability. Capability gaps are explicit errors or disabled operations, never silent behavior changes. Additional connectors can be prioritized from customer evidence without changing semantic/API contracts unnecessarily.

## Revisit trigger

A prioritized source-engine inventory and requirements for discovery, direct query, and sync are available. Lead reviews the first supported set; security reviews each credential and network model.
