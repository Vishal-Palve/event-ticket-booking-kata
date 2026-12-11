# Suggested prompts for reviewing Doorlist

These are follow-up prompts for a code review or interview practice session.

### Can two people buy the last ticket?

> Start with one available seat. Walk me through two users booking it at the same time. Point to the line where SQLite decides which request can proceed first. Then show me which assertions would fail if both requests succeeded.

### What happens if a booking fails halfway through?

> Suppose the seat count has been reduced and inserting the booking row fails. Trace that path through the transaction. Do the current tests prove the seat is restored? If there’s a gap, show me one failing test before proposing a change.

### Which price belongs on an old booking?

> I bought two ₹650 tickets. The organiser later changes the price to ₹800. What total will I see in My Bookings, and how many seats should return if I cancel? Trace the displayed total to its database field and identify the test that protects it.

### Where does the cancellation window close?

> An event starts at 7:00 PM in Pune. Compare a cancellation one second before the start with one at exactly 7:00 PM. Show how the API handles both timestamps and what happens if the browser still shows the Cancel button when the request arrives.

### Can the browser test catch the navigation bug?

> Search for “Late Set”, open My Bookings, then return to Discover. If the text box still says “Late Set” but every event is displayed, would the current browser test fail? Point to the assertion that answers this. Also check what happens if the bookings request finishes after I’ve returned to Discover.
