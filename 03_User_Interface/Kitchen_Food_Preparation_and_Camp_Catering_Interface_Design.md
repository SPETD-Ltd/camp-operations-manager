# UI-009 — Kitchen, Food Preparation and Camp Catering Interface Design

**Document ID:** UI-009  
**Version:** 0.1  
**Status:** Initial working draft — not formally approved  
**Document type:** User Interface Design  
**Scope:** Kitchen operations, food preparation, meal planning and camp catering

# Part 1 — Kitchen Interface, Cooks and Daily Meal Operations

## 1. Purpose

This document defines the user interface requirements for kitchen operations and camp catering within Camp Operations Manager.

The system should help kitchen personnel organise daily food preparation, identify food requirements, communicate purchasing needs and confirm deliveries.

The design must reflect the actual abilities and working conditions of the cooks.

The interface must be practical, visual and easy to operate, with minimal reading and writing required.

## 2. Design philosophy

The kitchen interface must be designed around the people who will actually use it.

Most cooks should not be expected to operate conventional office software.

The interface should therefore prioritise:

- Pictures rather than written descriptions.
- Large, clearly identifiable controls.
- Simple and consistent navigation.
- Minimal typing.
- Voice input where useful.
- Clear confirmation of completed actions.
- Familiar visual symbols.
- Very short instructions.

The system should not require users to understand complicated menus, tables or administrative terminology.

The objective is to make daily kitchen work easier, not to turn cooks into office administrators.

## 3. Intended users

The primary users are the camp cooks.

The interface must accommodate different levels of literacy and familiarity with electronic devices.

Some cooks may be comfortable with basic smartphone operations, while others may need almost entirely visual interaction.

The design must not assume that every cook can read English or write a detailed request.

Brian is a separate user involved in purchasing.

His purchasing interface must support Chinese and English, while the cooks' interface must remain appropriate for their own language and literacy requirements.

## 4. Kitchen interface principles

The kitchen interface should follow the common visual design of Camp Operations Manager:

- Dark green.
- Black.
- White.
- Muted reddish accent.

The exact colour values will be defined in the shared design system.

The kitchen interface should use:

- Large photographs or illustrations of food items.
- Large touch-friendly buttons.
- Simple status indicators.
- Clear visual separation between actions.
- Consistent placement of navigation controls.
- Minimal text.
- Confirmation before important submissions.

The same design principles should apply on Android tablets, handheld devices and desktop interfaces.

## 5. Kitchen home screen

The kitchen home screen should provide immediate access to the most important daily activities.

It should display:

- Today's meal information.
- Food requirements.
- Shopping requests.
- Deliveries expected.
- Deliveries awaiting confirmation.
- Outstanding food shortages.
- Important kitchen instructions.

The main actions should be visually prominent.

The cook should not have to navigate through several menus to prepare a food request or confirm a delivery.

## 6. Picture-led navigation

The main kitchen functions should be represented by large visual tiles.

Examples include:

- Prepare today's meals.
- Request food.
- View food items.
- Confirm delivery.
- Report a problem.
- View kitchen instructions.

Each tile should have a recognisable image or symbol and, where useful, a short text label.

The same visual representation should always mean the same thing.

The system should avoid changing the position or appearance of familiar controls unnecessarily.

## 7. Food item selection

Food items should be selectable through photographs or clear illustrations.

The system should support categories such as:

- Rice and other staple foods.
- Meat.
- Fish.
- Vegetables.
- Fruit.
- Cooking oil.
- Seasonings and spices.
- Bread and other food products.
- Drinks.
- Other kitchen supplies.

The categories should be configurable.

The system must not assume that every camp uses the same food items or purchasing quantities.

Users should be able to identify an item visually without needing to read its name.

Where an item is unfamiliar or visually similar to another item, the system should provide additional information through a short label, photograph or optional voice description.

## 8. Food request creation

The cook should be able to prepare a food request using a simple sequence.

The process should allow the cook to:

1. Open the food selection screen.
2. Select the required food item.
3. Indicate the required quantity.
4. Add another item.
5. Review the completed request.
6. Submit the request.

Quantity controls should use large buttons and simple increments.

The interface should support appropriate units such as kilograms, litres, packets, bags and individual items.

The unit should be clearly associated with the selected food item.

The system should not silently convert quantities or change the requested unit.

## 9. Request review

Before submission, the cook should be able to review the selected items.

The review screen should show:

- Food photograph.
- Item description, where available.
- Requested quantity.
- Unit.
- Any additional instruction.

The cook should be able to increase or decrease quantities and remove an item.

A clear confirmation action should submit the request.

After submission, the system should display a visual confirmation.

The original submitted request should remain available for reference.

## 10. Repeated food requirements

The system should make repeated food requests easier.

Commonly requested items should be easy to find.

The interface may provide access to previous requests or saved lists of frequently used items.

A cook should be able to reuse a previous list and adjust quantities rather than starting from an empty screen every time.

However, previous quantities must not automatically be treated as correct for the current request.

The cook must be able to review and confirm the quantities before submission.

## 11. Meal preparation overview

The system should provide a simple overview of daily meal preparation.

It should allow authorised users to identify the meals being prepared and the related food requirements.

The interface should distinguish between:

- Meals planned.
- Meals being prepared.
- Meals ready.
- Meals completed.
- Meals affected by missing ingredients or other problems.

The system should not impose a complicated production-planning process on the cooks.

The purpose is to provide useful coordination and visibility while allowing the cooks to manage the practical preparation of meals.

## 12. Meal planning information

Meal planning information should be configurable by camp and date.

Where meal information is entered, the system should be able to associate it with:

- Camp.
- Date.
- Meal period.
- Planned meal.
- Expected number of people catered for.
- Relevant food requirements.
- Special instructions.

The system should allow authorised personnel to update meal information.

Changes should remain traceable.

The interface should not assume that meal plans are identical every day or that every camp has the same catering arrangements.

## 13. Practical kitchen workflow

The daily kitchen workflow should remain simple.

The cook should be able to see what needs to be prepared, identify missing ingredients and submit food requests.

Brian should receive the relevant purchasing information through the purchasing workflow.

The cook should not need to manage supplier selection, purchase approvals or financial records.

The kitchen interface should concentrate on food preparation and the practical requirements of catering.

## 14. Acceptance criteria

The first kitchen interface prototype should demonstrate that:

- A cook can navigate the main functions using pictures.
- Food items can be selected without relying on written descriptions.
- Quantities can be entered using large, simple controls.
- Units are clearly identified.
- A food request can be reviewed before submission.
- Previous requests can be reused and adjusted.
- Daily meal information can be displayed clearly.
- Missing ingredients can be identified.
- The interface does not require unnecessary typing.
- The design is usable on a tablet or handheld device.
- The interface remains consistent with the overall application design.

**End of Part 1 of 4.**
# Part 2 — Food Requests, Purchasing Coordination and Deliveries

## 15. Purpose

This section defines how the kitchen communicates food requirements, follows purchasing progress and confirms deliveries.

The workflow should remain straightforward:

1. Cooks identify what is needed.
2. Food requests are submitted.
3. Brian receives the purchasing requirements.
4. Brian purchases the requested items.
5. Food is delivered to the camp.
6. The cooks confirm what has actually arrived.

The system should make this process visible without requiring cooks to manage purchasing administration.

## 16. Food request status

Each submitted food request should have a visible status.

Suggested statuses include:

- Draft.
- Submitted.
- Received for purchasing.
- Clarification required.
- Purchasing in progress.
- Partially purchased.
- Purchased.
- Partially delivered.
- Delivered.
- Completed.
- Cancelled.

The status should be understandable through both colour and a simple visual symbol.

The system should not require cooks to understand complicated administrative terminology.

## 17. Purchasing coordination

Submitted food requests should appear in the purchasing workflow used by Brian.

The information should be presented in Chinese and English.

Each request should preserve the original food item, requested quantity and unit.

Where photographs are available, they should be included to help identify the correct product.

Brian should be able to record:

- Item purchased.
- Actual quantity purchased.
- Purchase price.
- Supplier or shop.
- Purchase date.
- Items unavailable.
- Items requiring clarification.
- Expected delivery arrangements.

The cooks should not be required to repeat information already recorded in the request.

## 18. Changes and clarification

Sometimes a requested food item will be unavailable.

Brian should be able to report the problem and request clarification.

The system should allow the relevant person to respond.

Possible situations include:

- Item unavailable.
- Requested quantity unavailable.
- Different product offered.
- Price substantially different from expected.
- Unclear description.
- Possible substitution.

The system must not silently replace the requested item with another product.

A substitute should only be accepted after the appropriate clarification or approval.

The original request must remain preserved.

## 19. Partial purchases

A food request may be fulfilled only partially.

The system should allow Brian to record the quantity actually purchased for each item.

The interface should distinguish between:

- Requested quantity.
- Purchased quantity.
- Quantity still outstanding.
- Quantity delivered.

For example, if the cook requests 20 kg of rice and Brian purchases 15 kg, the system should retain the outstanding 5 kg.

The request should not automatically become completed.

The cooks should be able to see which items remain outstanding.

## 20. Delivery information

The system should support recording food deliveries to the camp.

A delivery record should include:

- Delivery date.
- Camp.
- Purchasing person.
- Supplier or shop.
- Items delivered.
- Quantities.
- Units.
- Supporting photographs, where useful.

Where several purchases are delivered together, the system should allow them to be recorded as one delivery while preserving the individual purchase information.

The interface should avoid forcing cooks to create separate administrative records for every bag or item.

## 21. Cook delivery confirmation

The cooks should have a simple screen for confirming food deliveries.

The screen should display the expected items with their photographs and quantities.

For each item, the cook should be able to indicate:

- Received correctly.
- Received in a different quantity.
- Missing.
- Damaged.
- Unsuitable.
- Requires clarification.

The controls should be large and visual.

The cook should be able to confirm the whole delivery or report individual problems.

## 22. Quantity verification

The system should distinguish between the quantity purchased and the quantity physically received.

For example:

- Requested: 20 kg.
- Purchased: 20 kg.
- Delivered: 18 kg.

The cook should be able to record the actual quantity received.

The system should preserve all three quantities.

It should not automatically assume that a purchase receipt proves the full quantity reached the kitchen.

## 23. Food quality and suitability

The cook should be able to report food that is unsuitable for use.

Examples include:

- Spoiled food.
- Damaged packaging.
- Incorrect product.
- Poor quality.
- Contaminated food.
- Incorrect size or type.
- Food unsuitable for the intended meal.

The interface should allow photographs and a short voice description.

Where food safety is concerned, the cook must be able to report the problem immediately.

The system should not require a lengthy form before a food safety concern can be raised.

## 24. Delivery discrepancies

When a discrepancy is reported, the system should create a record linked to the delivery and purchase.

The record should identify:

- Item.
- Expected quantity.
- Actual quantity received.
- Nature of the problem.
- Reporting person.
- Date and time.
- Photographs or voice recording.
- Follow-up action.
- Final resolution.

The General Managers should be able to review significant discrepancies.

The system should not automatically assign blame to Brian, the supplier or the cook.

## 25. Delivery completion

A delivery should be considered completed only when the relevant items have been physically received and checked.

The system should distinguish:

- Purchased.
- Delivered.
- Received and confirmed.
- Received with discrepancy.
- Partially received.
- Outstanding.

Where a discrepancy remains unresolved, the original record should remain available.

The system should preserve the history of corrections and follow-up actions.

## 26. Food request history

Cooks should be able to access previous food requests.

The history should allow them to identify:

- Previous items requested.
- Quantities requested.
- Delivery dates.
- Items received.
- Missing items.
- Outstanding requests.

The interface should use photographs and simple visual indicators wherever possible.

Previous requests should be reusable when preparing a new list.

However, previous quantities should never be copied automatically without review.

## 27. Management visibility

The General Managers should have visibility over important food purchasing and delivery issues.

The management view should highlight:

- Important food shortages.
- Outstanding food requests.
- Delayed purchases.
- Missing deliveries.
- Food quality problems.
- Significant price changes.
- Unresolved discrepancies.

Routine completed food requests should not create unnecessary management notifications.

The purpose is to highlight exceptions that require attention.

## 28. Acceptance criteria

The food request and delivery workflow should be tested to confirm that:

- Cooks can submit food requests using pictures.
- Brian receives the original requirements in Chinese and English.
- Requested quantities and units are preserved.
- Unavailable items can be reported.
- Substitutions require clarification.
- Partial purchases are supported.
- Purchased and delivered quantities remain distinct.
- Cooks can confirm individual items.
- Missing or unsuitable food can be reported easily.
- Photographs and voice reports can accompany discrepancies.
- Outstanding items remain visible.
- Completed requests remain available in the history.
- Management can identify significant unresolved problems.

**End of Part 2 of 4.**
# Part 3 — Kitchen Operations, Food Safety, Hygiene and Equipment

## 29. Purpose

This section defines the interface requirements for daily kitchen operations, food handling, hygiene, food safety and kitchen equipment.

The system should help cooks organise their work and report problems without introducing unnecessary administrative tasks.

Food safety information should be easy to record, understand and communicate.

## 30. Daily kitchen operations

The kitchen interface should support the practical organisation of daily work.

It should provide access to:

- Today's meal plan.
- Food preparation requirements.
- Available ingredients.
- Missing ingredients.
- Kitchen instructions.
- Equipment problems.
- Food safety notices.
- Outstanding tasks.

The interface should allow cooks to identify important information quickly.

It should not attempt to replace the cooks' practical judgement or dictate every step of food preparation.

## 31. Meal preparation progress

Where meal preparation progress is recorded, the system should use simple visual statuses.

Suggested statuses include:

- Not started.
- Preparing.
- Ready.
- Served.
- Completed.
- Delayed.
- Unable to prepare.

Cooks should be able to update progress with a simple action.

Where a meal is delayed or cannot be prepared, the cook should be able to report the reason using a short voice message or photograph.

The system should preserve the original update and its time.

## 32. Meal changes

Meal plans may change because of unavailable ingredients, unexpected deliveries or operational circumstances.

The interface should allow authorised users to update the meal plan.

Changes should identify:

- Original meal.
- Revised meal.
- Date and meal period.
- Reason for change.
- Person making the change.
- Relevant instructions.

The cooks should be able to see the latest approved information.

Previous versions should remain available for reference.

## 33. Food safety reporting

Food safety must be treated as an important operational responsibility.

The interface should allow cooks to report concerns immediately.

Examples include:

- Spoiled food.
- Suspected contamination.
- Unsafe storage conditions.
- Damaged food packaging.
- Pest activity.
- Problems with drinking water.
- Food that may be unsafe to serve.

The reporting process should require very little typing.

A cook should be able to select a relevant picture or symbol, take a photograph and record a short voice description.

Serious concerns should be brought to management attention promptly.

The system must not imply that food is safe merely because no report has been submitted.

## 34. Food storage

The interface should support recording basic food storage information.

Where appropriate, records may include:

- Food item.
- Storage location.
- Date received.
- Quantity.
- Expiry or best-before date.
- Storage condition.
- Person recording the information.

The system should support different storage locations, such as:

- Dry food storage.
- Refrigerators.
- Freezers.
- Other designated storage areas.

The storage structure should be configurable for each camp.

The system should not require a complicated warehouse-style inventory process for every kitchen item.

## 35. Expiry dates and food rotation

Where expiry or best-before dates are recorded, the system should help identify items approaching those dates.

The interface may provide warnings for:

- Items approaching expiry.
- Expired items.
- Items with no recorded expiry information.
- Food requiring inspection.

The interface should support sensible food rotation practices.

It should not automatically assume that every food item has the same storage life or that an expiry date can be interpreted without considering the product and storage conditions.

Food that is suspected to be unsafe should be reported and kept separate from food intended for consumption until the responsible person determines the appropriate action.

## 36. Refrigeration and storage equipment

The system should support recording problems with kitchen storage equipment.

Examples include:

- Refrigerator failure.
- Freezer failure.
- Temperature problems.
- Power interruptions.
- Damaged storage equipment.
- Water leaks.
- Door or sealing problems.

A cook should be able to report a problem quickly using a photograph or voice message.

The report should identify the affected equipment and camp.

Important problems should be visible to management and the relevant maintenance personnel.

Equipment repair records should be linked to the appropriate machinery or facilities records where applicable.

## 37. Food preparation hygiene

The interface should provide access to relevant kitchen hygiene instructions.

These may include:

- Hand washing.
- Cleaning food preparation surfaces.
- Cleaning utensils.
- Safe food storage.
- Separation of raw and cooked food.
- Waste handling.
- Cleaning schedules.

Instructions should be presented using pictures wherever possible.

The system should support management-approved instructions rather than inventing local food safety rules.

Where local regulations or professional guidance apply, the relevant procedures should be reviewed and approved before being adopted.

## 38. Cleaning activities

The kitchen interface should support simple cleaning task records.

Where a cleaning schedule is established, the record may include:

- Area or equipment.
- Cleaning task.
- Required frequency.
- Responsible person.
- Completion date.
- Problem or exception.
- Photograph, where useful.

The interface should make routine completion easy.

It should not require cooks to complete lengthy reports for ordinary cleaning activities.

Uncompleted important tasks should remain visible.

## 39. Kitchen equipment register

The system should support a record of relevant kitchen equipment.

Examples include:

- Cooking stoves.
- Ovens.
- Refrigerators.
- Freezers.
- Rice cookers.
- Cooking pots.
- Pans.
- Preparation equipment.
- Water dispensers.
- Other significant kitchen equipment.

Equipment records may include:

- Description.
- Photograph.
- Identification number, where applicable.
- Camp and location.
- Condition.
- Date acquired, where known.
- Maintenance history.
- Current status.

Small ordinary utensils do not necessarily require individual asset records.

The system should distinguish significant equipment from low-value kitchen consumables.

## 40. Equipment problems and maintenance requests

Cooks should be able to report equipment problems directly through the kitchen interface.

The report should allow:

- Selecting the equipment.
- Describing the problem.
- Taking a photograph.
- Recording a voice explanation.
- Indicating whether the equipment can still be used safely.

The system should notify the appropriate responsible person.

A serious safety concern should be reported immediately.

Where equipment must not be used, the system should make that restriction clearly visible.

The maintenance team should manage the technical diagnosis and repair through the machinery and maintenance module.

## 41. Kitchen water and utilities

The interface should support reporting problems affecting kitchen operations.

Examples include:

- No water.
- Insufficient water.
- Water quality concerns.
- Power interruption.
- Gas supply problems, where applicable.
- Drainage problems.

The cook should be able to report these problems with a simple action and optional photograph or voice message.

Reports should be linked to the relevant camp and facility.

Important problems affecting food preparation or safety should be brought to management attention.

## 42. Food leftovers

The system may support recording significant food leftovers where this information is useful for catering management.

The purpose is to help understand whether meal quantities are appropriate.

The interface should avoid requiring cooks to weigh or record every small leftover.

Where a simple record is useful, it may include:

- Meal.
- Date.
- Approximate quantity remaining.
- Reason, where known.
- Photograph, if useful.

The information may help management identify recurring overproduction or insufficient meal quantities.

It should not be used to assign blame to cooks without proper context.

## 43. Food waste

The interface should support reporting significant food waste.

Examples include:

- Spoiled food.
- Food damaged during storage.
- Food discarded because of contamination.
- Excessive leftovers.
- Food lost through equipment failure.

The record should distinguish avoidable waste from unavoidable circumstances.

The system should support photographs and short explanations.

Historical information may help management improve purchasing quantities, storage arrangements and meal planning.

## 44. Kitchen instructions and notices

Cooks should have access to relevant management instructions and kitchen notices.

These may include:

- Changes to meal arrangements.
- Food purchasing instructions.
- Hygiene requirements.
- Equipment restrictions.
- Temporary kitchen procedures.
- Important safety notices.

Instructions requiring acknowledgement should use the common Management Instructions workflow.

A notification delivered to a device must not be treated as an acknowledgement by the cook.

The interface should make important instructions easy to recognise.

## 45. Acceptance criteria

The kitchen operations interface should be tested to confirm that:

- Cooks can update meal preparation progress easily.
- Changes to meal plans are traceable.
- Food safety concerns can be reported quickly.
- Photographs and voice messages can accompany reports.
- Food storage locations can be recorded.
- Expiry warnings are supported where dates are available.
- Refrigeration and equipment problems can be reported.
- Hygiene instructions are accessible using pictures.
- Cleaning tasks can be recorded without excessive paperwork.
- Significant kitchen equipment can be registered.
- Maintenance problems reach the appropriate personnel.
- Water and utility problems can be reported.
- Significant leftovers and food waste can be recorded simply.
- Kitchen instructions and notices are accessible.
- The interface remains practical for users with limited literacy.

**End of Part 3 of 4.**
# Part 4 — Reporting, Management Oversight, Offline Operation, Security and Acceptance

## 46. Purpose

This section defines the remaining interface requirements for kitchen operations and camp catering.

It covers management visibility, reporting, notifications, offline operation, permissions, audit history and final acceptance criteria.

The objective is to provide management with reliable information while keeping the cooks' daily interface simple.

## 47. Kitchen dashboard for management

The General Managers should have access to a management overview of kitchen operations.

The dashboard should highlight:

- Current meal arrangements.
- Important food shortages.
- Outstanding food requests.
- Expected deliveries.
- Missing or incomplete deliveries.
- Food quality concerns.
- Food safety incidents.
- Kitchen equipment failures.
- Water or utility problems affecting catering.
- Important unresolved kitchen issues.

The dashboard should distinguish routine kitchen activity from problems requiring management attention.

Both General Managers should have access to the same company-wide information.

Their individual dashboard preferences should not change their underlying access rights.

## 48. Camp catering overview

Management should be able to view catering information by camp.

The overview should allow comparison of:

- Planned meals.
- Food requirements.
- Purchasing activity.
- Deliveries.
- Significant shortages.
- Food quality problems.
- Kitchen equipment issues.
- Reported catering difficulties.

The system should support company-wide and individual camp views.

Information should be presented clearly without unnecessary duplication.

## 49. Catering numbers

Where meal planning requires an estimate of the number of people to cater for, the system should record the relevant figure and its source.

The system should distinguish between:

- Employees recorded as present.
- Total camp population.
- Visitors or contractors.
- Actual people catered for.
- Estimated meal requirements.

These figures are not necessarily identical.

The system should not automatically assume that attendance records represent the exact number of people requiring meals.

The responsible person should be able to enter or confirm the catering figure.

## 50. Food purchasing reports

Management should be able to review food purchasing information over a selected period.

Reports may include:

- Food items requested.
- Quantities requested.
- Quantities purchased.
- Quantities delivered.
- Missing items.
- Supplier or shop.
- Purchase prices.
- Outstanding requests.
- Reported food quality problems.

The reports should distinguish estimated costs from actual recorded purchases.

Where possible, management should be able to follow a food item from the original request through purchasing and delivery confirmation.

## 51. Food expenditure allocation

The system should preserve the information required for later food-cost allocation between camps.

The current working approach is to allocate shared food expenditure using average camp headcount over the relevant period.

The system should retain:

- Original purchase records.
- Camp information.
- Relevant dates.
- Catering headcount information.
- Allocation period.
- Allocation method.
- Calculated allocation.

The calculation should remain configurable.

The accountant should review and validate the final accounting treatment.

The kitchen interface should not require cooks to understand accounting or cost allocation.

## 52. Kitchen performance information

The system may provide management with historical information useful for improving catering operations.

Examples include:

- Recurring food shortages.
- Repeated delivery discrepancies.
- Frequently unavailable products.
- Significant food waste.
- Repeated equipment problems.
- Changes in food purchasing prices.
- Differences between planned and actual catering numbers.

Such information should support practical decisions.

The system should not automatically score or rank cooks based on incomplete information.

Operational context must be considered before drawing conclusions.

## 53. Notifications

The system should provide notifications for important kitchen events.

Examples include:

- New purchasing instructions.
- Clarification requests.
- Expected food deliveries.
- Delivery completion.
- Food shortages.
- Food safety concerns.
- Equipment failures.
- Important changes to meal arrangements.

Notifications should be directed to the relevant people.

Routine updates should not create unnecessary interruptions.

Serious food safety concerns and major disruptions to catering should be brought to management attention promptly.

## 54. Offline operation

The kitchen interface must support offline use.

Connectivity may be unreliable or unavailable in camp locations.

Cooks should be able to continue permitted activities while offline, including:

- Viewing information already stored on the device.
- Preparing food requests.
- Recording delivery confirmations.
- Reporting food quality concerns.
- Reporting equipment problems.
- Taking photographs.
- Recording voice messages.

Records should be stored locally and synchronised when connectivity becomes available.

The interface should clearly indicate whether information is:

- Saved locally.
- Waiting to synchronise.
- Synchronising.
- Successfully synchronised.
- Not synchronised because of an error.

A cook must not be shown a successful synchronisation status when the information remains only on the device.

## 55. Synchronisation

Kitchen records should synchronise safely with the central company system.

The system should prevent duplicate food requests, delivery confirmations and incident reports.

Each transaction should have a unique identifier.

If information has been changed on more than one device while offline, the system should apply the common conflict-handling rules.

No original record should be silently overwritten.

Where human review is required, the system should identify the conflict and provide an authorised resolution process.

## 56. Photographs and voice recordings

The kitchen interface should support photographs and voice recordings as normal methods of communication.

These may be used for:

- Identifying food items.
- Preparing shopping lists.
- Reporting damaged food.
- Reporting unsuitable products.
- Confirming deliveries.
- Reporting food safety concerns.
- Reporting equipment problems.
- Explaining operational difficulties.

Original photographs and audio should be preserved.

Where speech recognition or translation is used, uncertain results should be identified rather than silently guessed.

The system should retain the original audio alongside any transcription or translation where applicable.

## 57. User permissions

Kitchen permissions should reflect actual responsibilities.

**Cooks**
- View relevant kitchen information.
- Prepare food requests.
- Confirm deliveries.
- Report food safety concerns.
- Report equipment problems.
- Update permitted meal preparation information.

**Purchasing personnel**
- View authorised food requests.
- Record purchases.
- Report unavailable items.
- Record delivery information.
- Attach receipts and photographs.

**Team Clerks**
- Assist with administrative records where authorised.
- Communicate relevant operational information.
- Submit reports and requests within their responsibilities.

**Team Leaders**
- View relevant camp or project information.
- Communicate operational requirements.
- Assist with coordination where appropriate.

**General Managers**
- Company-wide visibility.
- Management instructions.
- Review of significant issues.
- Approval and oversight.
- Configuration of authorised business rules.

Permissions should be configurable.

A user's access should not automatically extend to unrelated employee, medical, financial or confidential information.

## 58. Audit history

Important kitchen transactions should be auditable.

The system should record:

- User.
- Date and time.
- Device, where available.
- Original request or report.
- Changes made.
- Reason for correction, where applicable.
- Relevant authorisation.

The original submitted information should remain available.

Corrections should create traceable changes rather than silently rewriting history.

## 59. Language and accessibility

The kitchen interface should support the languages required by the actual users.

The system should allow the interface language to be selected independently for each user.

Pictures and symbols should remain consistent across languages.

Voice input should be considered where it can reduce the need for typing.

Translations of food safety and hygiene instructions should be reviewed by competent human speakers.

The system must not assume that an automatically generated translation is always accurate.

The interface should remain usable on small screens and in practical kitchen working conditions.

## 60. Device and operational security

Kitchen devices should follow the common company device-security rules.

The system should support:

- Assigned devices.
- Individual user accounts.
- Appropriate access restrictions.
- Automatic locking.
- Secure local storage.
- Remote revocation of access.
- Safe synchronisation.
- Recovery of unsynchronised records where possible.

Devices should not expose company information to unauthorised users.

A lost or damaged device should be reportable through the normal management process.

## 61. Training and practical testing

The kitchen interface should be tested with the actual intended users.

Testing should include:

- Navigating the home screen.
- Selecting food items by picture.
- Preparing a shopping request.
- Adjusting quantities.
- Reusing a previous request.
- Reviewing and submitting a request.
- Confirming food delivery.
- Reporting missing items.
- Reporting unsuitable food.
- Reporting a food safety concern.
- Reporting a refrigerator or freezer problem.
- Recording a cleaning task.
- Working offline.
- Synchronising records.
- Using photographs and voice messages.

Testing should observe whether users understand the interface without extensive explanation.

If cooks repeatedly hesitate, select the wrong control or need assistance, the interface should be improved.

The system must adapt to the users rather than forcing them to adapt to unnecessarily complicated software.

## 62. Final acceptance criteria

The kitchen and catering module should be accepted only when the following requirements are demonstrated:

- The interface is picture-led and practical for users with limited literacy.
- Food requests can be created and reviewed easily.
- Food quantities and units are preserved accurately.
- Purchasing information reaches the appropriate purchasing personnel.
- Chinese and English are supported in Brian's purchasing workflow.
- Cooks can confirm actual deliveries.
- Missing, damaged or unsuitable food can be reported.
- Food safety concerns can be raised immediately.
- Meal preparation information can be updated.
- Food storage and expiry information can be recorded where required.
- Kitchen equipment problems can be reported.
- Cleaning and hygiene information is accessible.
- Significant food waste can be recorded without excessive paperwork.
- Management can see important catering problems.
- Food expenditure information remains available for later allocation.
- Offline operation and synchronisation work reliably.
- Photographs and voice recordings remain linked to the relevant records.
- User permissions protect unrelated company information.
- Corrections and important actions remain auditable.
- The interface is consistent across supported platforms.
- Practical testing confirms that cooks can use the system successfully.

## 63. Document status

This document defines the initial working interface requirements for kitchen operations and camp catering.

It is not a final screen-by-screen specification.

Detailed screen layouts, food-item libraries, picture sets, language translations, validation rules and interaction behaviour will be developed during subsequent design and implementation.

The kitchen interface should be refined through practical testing with the intended users.

The final design must prioritise simplicity, reliability, accessibility and safe food handling.

**End of Part 4 of 4.**
