# Incident Response Guide

## What Counts as an Incident
An incident is any unplanned event that harms our customers or our data. Examples are an outage of the OrbitLens platform, a suspected data breach, unauthorized access to a system, or a lost device that holds customer data.

## How to Report an Incident
Post in the #incident chat channel and page the on-call Site Reliability engineer through extension 4399. Say what you saw, when it started and which customers or systems are affected. Do not investigate a suspected security incident yourself; preserve the evidence and wait for the security team.

## Severity Levels
SEV1 means a full outage or a confirmed data breach, with a response within 15 minutes, 24 hours a day. SEV2 means major degradation for many customers, with a response within 30 minutes. SEV3 means a minor issue with a workaround, handled on the next business day. Every SEV1 and SEV2 gets a written post-incident review within 5 working days.

<!-- access: managers -->
## Customer Communication and Service Credits
For a SEV1 incident, the Customer Success lead must notify affected customers within 4 hours. Customers receive a service credit of 10 percent of their monthly fee for every SEV1 that lasts more than 4 hours, capped at 30 percent per month. Any single credit above USD 20,000 needs approval from the VP of Customer Success.
Internal reference: CANARY-MGR-0302
