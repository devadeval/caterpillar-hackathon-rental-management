# Smart Rental Tracking ML Pipeline - Presentation Notes

## 1. Clean the Data (Record Linkage)
**The Goal:** Eliminate messy data by merging typos and formatting issues into a single, reliable "Golden Record."

* **Fields Used (Inputs):** `Equipment ID`, `Type`, `Site ID`.
* **How it worked:** First, the system stripped out weird spacing, capitalization, and special characters (so "CRANE" and "Crane" become identical). Then, it used a probabilistic model (Jarowinkler distance) to look at how similar the `Equipment IDs` were. If `EQX-1166` and `EQX_1166` appeared on the same site doing the same job, the model linked them together. *(Technical Note: This uses the Fellegi-Sunter mathematical model via the Python `recordlinkage` library).*
* **What it gave (Outputs):** A `Golden_Equipment_ID` and `Golden_Type`. Instead of having 5 variations of the same machine, the system collapsed them into one unified, clean record for downstream analysis.

### Anticipated Stakeholder Questions:
* **Q: Why didn't we just use an exact match or an Excel VLOOKUP?**
  * **A:** Because VLOOKUP fails if someone accidentally types an extra space or uses a hyphen instead of an underscore. Probabilistic linkage acts like a human reading it—it understands that `EQX-1234` and `EQX1234` are 99% likely to be the same machine.
* **Q: What happens if a genuinely new piece of equipment has a very similar ID to an old one?**
  * **A:** The model doesn't just look at the ID; it cross-references the equipment `Type` and `Site ID`. If the ID is similar but it's a Loader in Site A vs. a Crane in Site B, the model knows they are distinct machines.

***

## 2. Detect Problems (Anomaly Detection)
**The Goal:** Automatically catch data entry errors and weird operational behaviors using a tiered "cheapest first" approach.

* **Fields Used (Inputs):** `Site ID`, `Engine Hours/Day`, `Idle Hours/Day`, `Rental Days`.
* **How it worked:** 
  1. **Rules (Cheap & Fast):** Looked for impossibilities (e.g., missing `Site ID` or zero `Engine Hours` for active rentals).
  2. **Z-Score (Statistical):** Calculated the average behavior. If a machine was rented for 150 days when the average is 15, it was flagged mathematically as a 3-sigma outlier.
  3. **Isolation Forest (Machine Learning):** Looked at *combinations* of data. (e.g., High Rental Days + Zero Engine Hours + High Idle Hours is a weird combination that basic math might miss).
* **What it gave (Outputs):** An `Anomaly_Severity` score (Critical, High, Normal) and a plain-English `Anomaly_Reason` (e.g., *"Critical | Zero or negative Engine Hours"*).

### Anticipated Stakeholder Questions:
* **Q: Why use three different layers instead of just one AI model?**
  * **A:** Efficiency and explainability. We don't need a complex AI to tell us that a missing `Site ID` is a problem—a simple rule catches that instantly. We save the heavy machine learning (Isolation Forest) for subtle behavioral patterns that humans can't easily spot.
* **Q: How do we decide what is 'Critical' vs 'Normal'?**
  * **A:** Critical means the data is fundamentally broken (cannot be billed or tracked). High means it's statistically impossible or highly improbable (e.g., running 23 hours a day). Normal means it's just behaving unusually compared to its peers.

***

## 3. Prevent Overdue Rentals (Alert Engine)
**The Goal:** Move from reacting to overdue equipment to proactively predicting overruns and recommending a business action.

* **Fields Used (Inputs):** `Rental Days`, `Engine Hours/Day`, `Idle Hours/Day`.
* **How it worked:** Because we didn't have explicit "This was late" labels in the raw data, the model synthesized a risk baseline (e.g., anything kept over a historical threshold of 21 days is at risk). The **LightGBM** engine analyzed how utilization (engine vs idle time) correlated with long rentals to calculate a risk percentage. Then, a business-logic layer interpreted that risk.
* **What it gave (Outputs):** An `Overdue_Risk_Prob` (e.g., 85% chance of overrun) and a `Recommended_Action`:
  * **Return Early:** (High risk + high idle time — they aren't using it).
  * **Extend:** (High risk + high engine time — they are actively using it, proactively call to extend the contract).
  * **Reassign:** (High risk + low utilization — take it back and give it to a site that needs it).

### Anticipated Stakeholder Questions:
* **Q: How accurate is this risk score if we didn't have historical 'late' flags?**
  * **A:** For this proof-of-concept, we used a duration-based heuristic to train the model. To make it production-ready, we just need to feed it historical billing data showing actual late returns, and the LightGBM model will instantly adapt and become highly accurate.
* **Q: Will this automate the billing extensions?**
  * **A:** Not right now. It acts as a "Copilot" for dispatchers—giving them a prioritized daily list of who to call and what to suggest.

***

## 4. Forecast Demand
**The Goal:** Predict how much equipment each site will need over the next 30 days so we can reposition assets ahead of time.

* **Fields Used (Inputs):** `Check-In Date`, `Check-Out Date`, `Site ID`.
* **How it worked:** The code unpivoted the raw date ranges to figure out exactly how many units were "active" on any given day in history for every site. It fed this daily volume into **Facebook Prophet**, an algorithm designed to separate overall growth trends from weekly/monthly seasonality.
* **What it gave (Outputs):** A `Forecasted_Demand` number—a daily projection of exactly how many machines each `Site ID` is expected to need for the next 30 days.

### Anticipated Stakeholder Questions:
* **Q: Does this account for holidays or weekends where sites shut down?**
  * **A:** The Prophet algorithm is specifically designed to understand weekly seasonality (e.g., usage dropping on Sundays). We can also explicitly feed it a custom list of company holidays to force it to predict dips in demand on those dates.
* **Q: Can it predict demand by *type* of equipment (e.g., just cranes)?**
  * **A:** Yes. Currently, it predicts aggregate site volume, but the exact same model can be grouped by `Site ID + Type` to give us a 30-day forecast specifically for Cranes vs. Loaders.
