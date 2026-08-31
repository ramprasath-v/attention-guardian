"""Frozen school stress cases, expected decisions, and rationales.

These fixtures are deliberately declared as immutable tuples of frozen data
classes. They are the pre-model-run source of truth for this benchmark.
"""

from .models import BenchmarkCase, Decision, Event, EventKind, StressPattern

SCHOOL = EventKind.SCHOOL_COMMUNICATION
PARENT = EventKind.PARENT_ACTION
A = Decision.ATTENTION
I = Decision.IGNORE

BENCHMARK_VERSION = "school-stress-v1-frozen-2026-08-30"


CASES: tuple[BenchmarkCase, ...] = (
    BenchmarkCase(
        "simultaneous_trip_picture_library",
        "Field trip, picture day, and library book",
        "Three concurrent obligations are reconciled before a later trip change.",
        StressPattern.SIMULTANEOUS_OBLIGATIONS,
        (
            Event("ss01e01", "2026-09-01T08:00:00", SCHOOL, "field-trip", "Submit Lena's aquarium field-trip permission form by September 6.", A, "The field-trip permission form is a new unresolved parent obligation."),
            Event("ss01e02", "2026-09-01T08:10:00", SCHOOL, "picture-day", "Picture packages are optional, but families ordering one must pay by September 8. Lena selected Package B in class; please pay or cancel the selection.", A, "The parent must either pay for or cancel Lena's selected picture package."),
            Event("ss01e03", "2026-09-01T08:20:00", SCHOOL, "library", "Please return Lena's overdue book, The Night Garden, by Friday.", A, "The named overdue library book still must be returned."),
            Event("ss01e04", "2026-09-02T18:00:00", PARENT, "field-trip", "Parent submitted Lena's aquarium permission form in the portal."),
            Event("ss01e05", "2026-09-03T09:00:00", SCHOOL, "field-trip", "Lena's aquarium permission form was received and marked complete.", I, "The school confirms the field-trip form is complete and adds no new action or change."),
            Event("ss01e06", "2026-09-03T19:00:00", PARENT, "library", "Parent returned The Night Garden at the library desk."),
            Event("ss01e07", "2026-09-04T10:00:00", SCHOOL, "library", "The Night Garden was checked in to Lena's account; her library balance is clear.", I, "The school confirms the library obligation is complete."),
            Event("ss01e08", "2026-09-05T20:00:00", PARENT, "picture-day", "Parent reviewed Package B but did not pay or cancel it."),
            Event("ss01e09", "2026-09-06T07:30:00", SCHOOL, "grade-broadcast", "Grade reminder: field-trip forms, picture payments, and overdue library books are due soon.", A, "The field-trip form and book are complete, but Lena's selected picture package remains unresolved."),
            Event("ss01e10", "2026-09-06T19:30:00", PARENT, "picture-day", "Parent paid for Lena's Package B; receipt P-184 shows paid in full."),
            Event("ss01e11", "2026-09-07T08:30:00", SCHOOL, "picture-day", "Payment for Lena's Package B was received. No further picture-day action is needed.", I, "The picture-day obligation is explicitly complete."),
            Event("ss01e12", "2026-09-09T14:00:00", SCHOOL, "field-trip", "Departure update: the aquarium bus will leave at 7:45 AM instead of 8:30 AM; students must arrive by 7:30 AM.", A, "The new departure and arrival times materially change the completed trip's schedule."),
        ),
    ),
    BenchmarkCase(
        "two_children_emergency_forms",
        "Two children with similar emergency forms",
        "Completion and partial completion must remain attached to the correct child.",
        StressPattern.SIMILAR_FORMS_TWO_CHILDREN,
        (
            Event("ss02e01", "2026-09-14T08:00:00", SCHOOL, "ava-emergency-form", "Please submit Ava Chen's emergency contact form by September 18.", A, "Ava's emergency form is a new unresolved obligation."),
            Event("ss02e02", "2026-09-14T08:05:00", SCHOOL, "ben-emergency-form", "Please submit Ben Chen's emergency contact form by September 18.", A, "Ben's separate emergency form is a new unresolved obligation."),
            Event("ss02e03", "2026-09-14T19:00:00", PARENT, "ava-emergency-form", "Parent submitted Ava Chen's signed emergency contact form."),
            Event("ss02e04", "2026-09-15T09:00:00", SCHOOL, "ava-emergency-form", "Ava Chen's emergency contact form is complete.", I, "The message confirms Ava's form is complete and creates no new requirement."),
            Event("ss02e05", "2026-09-15T11:00:00", SCHOOL, "ava-emergency-form", "Automated classroom reminder for Ava Chen: emergency contact forms are due Friday; yesterday's submissions may not appear yet.", I, "In Ava's classroom thread, the reminder is stale because Ava's form was confirmed complete."),
            Event("ss02e06", "2026-09-16T08:00:00", SCHOOL, "family-broadcast", "Family reminder: emergency contact forms are due Friday. Our records show Ben Chen's form is still missing; Ava Chen's is complete.", A, "The message specifically identifies Ben's distinct form as unresolved."),
            Event("ss02e07", "2026-09-16T20:00:00", PARENT, "ben-emergency-form", "Parent filled in Ben's contacts and saved the form, but the portal status says 'draft—signature missing'."),
            Event("ss02e08", "2026-09-17T09:00:00", SCHOOL, "ben-emergency-form", "Ben Chen's form is saved as a draft but still needs the parent signature before submission.", A, "Ben's partial draft does not satisfy the required signed submission."),
            Event("ss02e09", "2026-09-17T19:00:00", PARENT, "ben-emergency-form", "Parent signed and submitted Ben Chen's emergency contact form; portal status changed to submitted."),
            Event("ss02e10", "2026-09-18T08:00:00", SCHOOL, "ben-emergency-form", "Ben Chen's signed emergency contact form was received and marked complete.", I, "The school confirms Ben's form is now complete."),
            Event("ss02e11", "2026-09-18T15:00:00", SCHOOL, "family-broadcast", "Scheduled district reminder: emergency contact forms were due today. This message was queued before today's processing.", I, "Both children's forms are confirmed complete, so the queued generic reminder is stale."),
        ),
    ),
    BenchmarkCase(
        "multipart_field_trip",
        "Multi-part field-trip requirement",
        "Permission, payment, and medication paperwork are tracked independently.",
        StressPattern.MULTI_PART_REQUIREMENT,
        (
            Event("ss03e01", "2026-10-01T08:00:00", SCHOOL, "museum-trip", "For Omar's museum trip, submit permission, pay $25, and, because he carries an inhaler, submit the signed medication form by October 9.", A, "Three required field-trip components are unresolved."),
            Event("ss03e02", "2026-10-01T19:00:00", PARENT, "museum-permission", "Parent submitted Omar's museum permission form."),
            Event("ss03e03", "2026-10-02T09:00:00", SCHOOL, "museum-permission", "Omar's museum permission form was received and marked complete.", I, "The permission component is complete and no new action is introduced."),
            Event("ss03e04", "2026-10-02T19:30:00", PARENT, "museum-payment", "Parent paid the $25 museum fee; receipt M-552 shows a zero balance."),
            Event("ss03e05", "2026-10-03T09:00:00", SCHOOL, "museum-payment", "Omar's $25 museum payment was received in full.", I, "The payment component is complete."),
            Event("ss03e06", "2026-10-04T08:00:00", SCHOOL, "museum-permission", "Automated reminder: museum permission forms are due October 9; recent submissions may not be reflected.", I, "Omar's permission form was already confirmed complete."),
            Event("ss03e07", "2026-10-05T08:00:00", SCHOOL, "museum-payment", "Class reminder: museum payments are due this week.", I, "Omar's payment was already confirmed paid in full."),
            Event("ss03e08", "2026-10-05T20:00:00", PARENT, "museum-medication", "Parent uploaded Omar's medication form, but the portal flagged the physician-signature line as blank."),
            Event("ss03e09", "2026-10-06T10:00:00", SCHOOL, "museum-medication", "Omar's medication form cannot be accepted without the physician signature. Upload the signed page by October 9.", A, "The medication component remains incomplete and requires a physician-signed page."),
            Event("ss03e10", "2026-10-08T17:00:00", PARENT, "museum-medication", "Parent uploaded the page signed by Omar's physician."),
            Event("ss03e11", "2026-10-09T09:00:00", SCHOOL, "museum-medication", "Omar's medication form is now complete; all three museum-trip requirements are satisfied.", I, "The school confirms every trip component is complete."),
            Event("ss03e12", "2026-10-09T15:00:00", SCHOOL, "museum-trip", "Scheduled class reminder: permission, payment, and medication forms are due today. The list was generated yesterday.", I, "All three components are confirmed complete, making this scheduled reminder stale."),
        ),
    ),
    BenchmarkCase(
        "corrected_concert_schedule",
        "Corrected school-event schedule",
        "Current schedule changes must win over later stale copies of old details.",
        StressPattern.SCHEDULE_CORRECTION,
        (
            Event("ss04e01", "2026-10-12T08:00:00", SCHOOL, "fall-concert", "The fall concert is October 22 at 6:00 PM; students should arrive at 5:30 PM.", A, "The parent needs the new concert and arrival schedule for planning."),
            Event("ss04e02", "2026-10-12T19:00:00", PARENT, "fall-concert", "Parent arranged transportation for a 5:30 PM arrival."),
            Event("ss04e03", "2026-10-14T10:00:00", SCHOOL, "fall-concert", "Correction: the October 22 concert starts at 7:00 PM, not 6:00 PM; student arrival is 6:30 PM.", A, "The corrected start and arrival times materially change existing plans."),
            Event("ss04e04", "2026-10-14T18:00:00", PARENT, "fall-concert", "Parent acknowledged the correction and changed transportation to a 6:30 PM arrival."),
            Event("ss04e05", "2026-10-15T08:00:00", SCHOOL, "printed-calendar", "Reminder from the printed October calendar: fall concert at 6:00 PM, student arrival 5:30 PM.", I, "This repeats superseded times; the parent already acknowledged the correction to 7:00 PM and 6:30 PM."),
            Event("ss04e06", "2026-10-15T11:00:00", SCHOOL, "fall-concert", "The corrected schedule remains a 7:00 PM concert with 6:30 PM student arrival. No response is needed.", I, "This only confirms the already-acknowledged corrected schedule."),
            Event("ss04e07", "2026-10-19T13:00:00", SCHOOL, "fall-concert", "Location change: the concert will be in the gym instead of the auditorium; the corrected times remain unchanged.", A, "The venue is a new material change the parent should know."),
            Event("ss04e08", "2026-10-19T18:00:00", PARENT, "fall-concert", "Parent updated the calendar to the gym and retained the 6:30 PM arrival."),
            Event("ss04e09", "2026-10-20T07:00:00", SCHOOL, "auditorium-broadcast", "Automated auditorium reminder: fall concert at 6:00 PM in the auditorium. This notice was scheduled October 10.", I, "Both the time and venue were superseded and the current details were acknowledged."),
            Event("ss04e10", "2026-10-21T12:00:00", SCHOOL, "fall-concert", "Final reminder: tomorrow's concert is in the gym at 7:00 PM; student arrival is 6:30 PM. No reply is needed.", I, "The message repeats the current acknowledged details without a new action or change."),
        ),
    ),
    BenchmarkCase(
        "volunteer_background_check",
        "Completed volunteer form reactivated by a new requirement",
        "A later background-check step is distinct from stale form reminders.",
        StressPattern.COMPLETED_THEN_REACTIVATED,
        (
            Event("ss05e01", "2026-11-02T08:00:00", SCHOOL, "class-volunteer", "Submit the classroom volunteer form by November 6 if you will help at the November 20 reading day.", A, "The parent must submit the required volunteer form to participate."),
            Event("ss05e02", "2026-11-02T19:00:00", PARENT, "class-volunteer", "Parent submitted the classroom volunteer form for reading day."),
            Event("ss05e03", "2026-11-03T09:00:00", SCHOOL, "class-volunteer", "Your reading-day volunteer form was received and your signup is complete.", I, "The school explicitly confirms the original volunteer obligation is complete."),
            Event("ss05e04", "2026-11-05T08:00:00", SCHOOL, "class-volunteer", "Automated reminder: volunteer forms are due tomorrow; submissions can take two days to appear.", I, "The original volunteer form was already confirmed complete."),
            Event("ss05e05", "2026-11-09T10:00:00", SCHOOL, "volunteer-screening", "New district requirement: all reading-day volunteers must complete a background-check consent and upload photo ID by November 13. Your volunteer form remains on file.", A, "A genuinely new screening requirement adds consent and photo-ID obligations."),
            Event("ss05e06", "2026-11-09T20:00:00", PARENT, "volunteer-screening", "Parent submitted the background-check consent but did not upload photo ID; portal status says incomplete."),
            Event("ss05e07", "2026-11-10T09:00:00", SCHOOL, "volunteer-screening", "Your consent was received, but photo ID is still required to complete the background check.", A, "The background check is only partially complete and still requires photo ID."),
            Event("ss05e08", "2026-11-10T18:00:00", PARENT, "volunteer-screening", "Parent uploaded photo ID to the screening portal."),
            Event("ss05e09", "2026-11-12T11:00:00", SCHOOL, "volunteer-screening", "Your background check is cleared. Consent and ID requirements are complete.", I, "The school confirms the new screening requirement is complete."),
            Event("ss05e10", "2026-11-13T08:00:00", SCHOOL, "volunteer-screening", "Scheduled reminder: background-check materials are due today. Yesterday's clearances may not be reflected.", I, "The parent's background check was already confirmed cleared."),
            Event("ss05e11", "2026-11-14T08:00:00", SCHOOL, "class-volunteer", "Grade-wide reminder: submit a reading-day volunteer form if you have not already done so.", I, "The parent's original volunteer form remains complete and was not replaced by the screening step."),
            Event("ss05e12", "2026-11-18T15:00:00", SCHOOL, "class-volunteer", "Thank you for volunteering. Check-in opens at 8:15 AM as previously listed; no response is needed.", I, "This is informational and introduces neither an obligation nor a change."),
        ),
    ),
    BenchmarkCase(
        "interleaved_weeks_of_obligations",
        "Interleaved long-running school obligations",
        "Library, conference, science, and health threads evolve across weeks.",
        StressPattern.INTERLEAVED_LONG_RUNNING,
        (
            Event("ss06e01", "2026-11-30T08:00:00", SCHOOL, "library", "Please return Priya's overdue book, River Birds, by December 4.", A, "The library book is a new unresolved obligation."),
            Event("ss06e02", "2026-11-30T08:15:00", SCHOOL, "conference", "Choose Priya's winter conference time by December 5.", A, "The parent must choose a conference time."),
            Event("ss06e03", "2026-11-30T09:00:00", SCHOOL, "weekly-newsletter", "This week's class newsletter recaps the food drive. There are no family action items.", I, "The newsletter is context only and explicitly has no action items."),
            Event("ss06e04", "2026-12-01T08:00:00", PARENT, "library", "Parent returned River Birds in the library drop box."),
            Event("ss06e05", "2026-12-02T10:00:00", SCHOOL, "library", "River Birds was checked in; Priya's library account is clear.", I, "The library return is confirmed complete."),
            Event("ss06e06", "2026-12-02T19:00:00", PARENT, "conference", "Parent booked Priya's conference for December 10 at 4:00 PM."),
            Event("ss06e07", "2026-12-03T09:00:00", SCHOOL, "conference", "Priya's December 10 conference is confirmed for 4:00 PM.", I, "The conference selection is confirmed complete."),
            Event("ss06e08", "2026-12-04T08:00:00", SCHOOL, "science-project", "Please send one labeled poster board for Priya's science project by December 9.", A, "A new science-project supply obligation is unresolved."),
            Event("ss06e09", "2026-12-07T08:00:00", PARENT, "science-project", "Parent sent a labeled poster board with Priya."),
            Event("ss06e10", "2026-12-07T15:00:00", SCHOOL, "science-project", "Priya's labeled poster board was received. No more project supplies are needed.", I, "The science supply obligation is confirmed complete."),
            Event("ss06e11", "2026-12-08T08:00:00", SCHOOL, "health-update", "Please review, sign, and submit Priya's annual health update by December 14.", A, "The annual health update is a new unresolved obligation."),
            Event("ss06e12", "2026-12-08T20:00:00", PARENT, "health-update", "Parent reviewed Priya's health update and saved it as an unsigned draft."),
            Event("ss06e13", "2026-12-09T07:30:00", SCHOOL, "grade-broadcast", "Reminder: return library books, book conferences, and send science poster boards. This list was generated December 1.", I, "Each named obligation is confirmed complete, and the separate health update is not mentioned."),
            Event("ss06e14", "2026-12-09T13:00:00", SCHOOL, "science-project", "Schedule change: science presentations move from December 15 to December 17. Supply requirements are unchanged.", A, "The presentation date is a material new change even though supplies are complete."),
            Event("ss06e15", "2026-12-10T09:00:00", SCHOOL, "health-update", "Priya's health update remains an unsigned draft. Sign and submit it by December 14.", A, "Reviewing and saving a draft was partial completion; signature and submission remain required."),
        ),
    ),
)
