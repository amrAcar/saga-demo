# 🎓 Saga Pattern Mastery Test
## Advanced Knowledge Assessment for Your Order Management System

**Instructions**: Answer each question thoroughly. Some require code analysis, others test theoretical understanding. Take your time and research when needed!

---

## **Section 1: Architecture & Design Patterns (25 points)**

### Q1.1 (5 points) - Orchestration vs Choreography
Your system uses the **orchestration** pattern. Explain:
- What would a **choreography-based** version of your order flow look like?
- What are 3 specific advantages and 3 specific disadvantages of orchestration vs choreography for your use case?
- How would error handling differ between the two approaches?

### Q1.2 (5 points) - Failure Scenarios
Given this sequence in your orchestrator:
```python
# Step 1: verify_customer - SUCCESS
# Step 2: create_ticket - SUCCESS  
# Step 3: authorize_card - FAILURE
```
- Which compensation tasks will be triggered and in what order?
- What happens if `cancel_reservation` compensation fails? 
- How could you make compensation more reliable?

### Q1.3 (5 points) - State Management
Your saga store is in-memory. Analyze the implications:
- What happens if the order service crashes during step 3 of a saga?
- How would you implement durable state? What are the tradeoffs?
- What consistency guarantees does your current system provide?

### Q1.4 (5 points) - Concurrency & Race Conditions
- What happens if two sagas try to authorize the same customer's card simultaneously?
- How does your Celery task routing prevent cross-contamination between sagas?
- What race condition could occur between `approve_ticket` and `reject_ticket`?

### Q1.5 (5 points) - Message Envelope Design
Analyze your envelope structure:
```json
{
  "type": "command:verify_customer",
  "saga_id": "abc-123",
  "correlation_id": "xyz-456", 
  "payload": {...},
  "metadata": {}
}
```
- Why is `correlation_id` separate from `saga_id`?
- How would you add **idempotency** support to prevent duplicate processing?
- What additional metadata would be useful for observability?

---

## **Section 2: Implementation Deep Dive (30 points)**

### Q2.1 (8 points) - Celery Task Discovery Problem
Your orchestrator calls `self.celery.send_task("consumer_service.verify_customer", ...)`. 
- Explain the **technical challenge** this creates with separate Celery instances per service
- Why doesn't the order service "know" about consumer service tasks by default?
- How does your current routing configuration solve this? What are the limitations?
- Propose an alternative architecture that avoids this problem entirely

### Q2.2 (7 points) - Timeout & Retry Strategies  
Your orchestrator uses `.get(timeout=10)`:
- What happens if `restaurant_service.create_ticket` takes 15 seconds?
- How would you implement **exponential backoff** for transient failures?
- Design a retry policy: which steps should retry vs fail immediately?
- How would you handle **partial failures** (task succeeds but response is lost)?

### Q2.3 (8 points) - Compensation Logic Analysis
Examine this compensation code:
```python
for step in reversed(steps):
    if name == "restaurant.create" and result.get("success"):
        # trigger cancel_reservation
```
- Why check `result.get("success")` before compensating?
- What's missing from this compensation approach? 
- How would you handle compensation failures?
- Design a **two-phase compensation** strategy

### Q2.4 (7 points) - Schema Evolution
Your `OrderRequest` schema has:
```python
class OrderRequest(BaseModel):
    order_id: str
    customer: CustomerInfo
    amount: float
    # ...
```
- How would you add a new field `delivery_address` without breaking existing sagas?
- What happens if you remove the `customer.name` field?  
- Design a **versioning strategy** for your message schemas

---

## **Section 3: Distributed Systems Challenges (25 points)**

### Q3.1 (8 points) - CAP Theorem Application
- Which of Consistency, Availability, Partition-tolerance does your system prioritize?
- How does RabbitMQ going down affect your system's availability?
- What would happen if there's a network partition between order service and accounting service?

### Q3.2 (9 points) - Exactly-Once Processing
Your system currently provides **at-least-once** delivery:
- Give a concrete example of how duplicate processing could occur
- How would you implement **idempotent** consumer verification?
- Design an **exactly-once** guarantee for the card authorization step
- What are the performance implications of exactly-once semantics?

### Q3.3 (8 points) - Observability & Debugging
A saga has been "in progress" for 30 minutes:
- What debugging steps would you take?
- How would you add **distributed tracing** to track requests across services?
- Design a **saga monitoring dashboard** - what metrics would you show?
- How would you implement **dead letter queues** for failed messages?

---

## **Section 4: Advanced Saga Patterns (20 points)**

### Q4.1 (10 points) - Saga Variants
Your system uses **forward recovery** (compensations). Compare these alternatives:
- **Backward recovery**: How would you implement rollback snapshots?
- **Mixed approach**: When would you use compensation vs rollback?
- **Nested sagas**: How would you handle a saga that spawns sub-sagas?
- **Parallel steps**: How could you run `verify_customer` and `authorize_card` concurrently?

### Q4.2 (10 points) - Real-World Extensions  
Design solutions for these production scenarios:
- **Saga timeouts**: Auto-cancel sagas after 1 hour
- **Priority processing**: VIP customers get faster processing  
- **Circuit breaker**: Stop calling failing services temporarily
- **Saga replay**: Re-run a failed saga from a specific step

---

## **Bonus Challenge: System Design (Extra Credit - 15 points)**

### Design a "Cancel Order" Feature
A customer wants to cancel their order mid-saga. Design the complete solution:

1. **API Design**: What endpoints would you add?
2. **State handling**: How do you handle cancellation during different saga steps?
3. **Compensation**: What's the difference between saga failure compensation and user cancellation?
4. **Race conditions**: What if cancellation arrives during step execution?
5. **Refund logic**: How do you handle partial refunds for multi-step failures?

**Implementation**: Write pseudocode for the `cancel_order` orchestrator method.

---

## **Scoring Guide**
- **90-100%**: Saga Expert - Deep understanding of distributed systems
- **80-89%**: Advanced Practitioner - Ready for production implementations  
- **70-79%**: Solid Foundation - Good grasp of core concepts
- **60-69%**: Developing Knowledge - More study needed
- **<60%**: Learning Mode - Focus on fundamentals first

---

**Tips for Success:**
- Draw diagrams for complex scenarios
- Think about edge cases and failure modes
- Consider both technical and business implications
- Reference your actual code when answering implementation questions
- Research unfamiliar concepts - learning is the goal!

**Good luck! This test will definitely challenge your understanding and help you become a Saga pattern expert! 🚀**