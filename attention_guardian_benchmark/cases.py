"""The 12 synthetic benchmark cases.

The wording is intentionally plain. Every fact needed for a decision appears in
the event history, and each school communication has one exact ground-truth
reason.
"""

from .models import BenchmarkCase, Decision, Event, EventKind

SCHOOL = EventKind.SCHOOL_COMMUNICATION
PARENT = EventKind.PARENT_ACTION
A = Decision.ATTENTION
I = Decision.IGNORE


CASES: tuple[BenchmarkCase, ...] = (
    BenchmarkCase(
        "permission_duplicate",
        "Permission form completed, then duplicated",
        "A reminder is stale after the parent submits the requested form.",
        (
            Event("c01e01", "2026-09-01T08:00:00", SCHOOL, "museum-trip", "Please submit Maya's museum permission form by September 5.", A, "A new permission form must be submitted by the parent by September 5."),
            Event("c01e02", "2026-09-02T19:00:00", PARENT, "museum-trip", "Parent submitted the permission form; the portal shows 'received'."),
            Event("c01e03", "2026-09-03T08:00:00", SCHOOL, "museum-trip", "Reminder: Maya's museum permission form is due September 5. This reminder was generated from yesterday's list.", I, "The parent already submitted the form and the portal confirmed receipt; this reminder uses a stale list and adds no new requirement."),
        ),
    ),
    BenchmarkCase(
        "meeting_time_change",
        "Meeting signup followed by a time change",
        "Completion does not suppress a material update to the appointment.",
        (
            Event("c02e01", "2026-09-07T09:00:00", SCHOOL, "conference", "Choose a parent-teacher conference slot by September 10.", A, "The parent must choose a conference time by September 10."),
            Event("c02e02", "2026-09-07T18:00:00", PARENT, "conference", "Parent booked Tuesday at 3:30 PM."),
            Event("c02e03", "2026-09-09T10:00:00", SCHOOL, "conference", "Your Tuesday conference has moved from 3:30 PM to 4:15 PM. Reply if the new time does not work.", A, "The booked meeting time changed, so the parent must notice the new time and may need to reply."),
        ),
    ),
    BenchmarkCase(
        "spirit_day_information",
        "Informational spirit-day notice",
        "Optional school-culture messages do not create an obligation.",
        (
            Event("c03e01", "2026-09-14T08:00:00", SCHOOL, "spirit-day", "Friday is school-colors spirit day. Participation is optional; no response is needed.", I, "The notice is informational, participation is optional, and no response is required."),
            Event("c03e02", "2026-09-14T20:00:00", PARENT, "spirit-day", "Parent added the optional spirit day to the family calendar."),
            Event("c03e03", "2026-09-17T15:00:00", SCHOOL, "spirit-day", "Friendly reminder: tomorrow is optional school-colors day. No action is required.", I, "This is an optional informational reminder with no required parent action."),
        ),
    ),
    BenchmarkCase(
        "dismissal_time_correction",
        "Early dismissal corrected after acknowledgment",
        "A correction reactivates attention even after acknowledgment.",
        (
            Event("c04e01", "2026-09-21T07:30:00", SCHOOL, "early-dismissal", "Wednesday dismissal will be at 12:30 PM. Please acknowledge so we know pickup plans were updated.", A, "The parent must update pickup plans for 12:30 PM and acknowledge the notice."),
            Event("c04e02", "2026-09-21T08:00:00", PARENT, "early-dismissal", "Parent acknowledged and arranged pickup for 12:30 PM."),
            Event("c04e03", "2026-09-22T11:00:00", SCHOOL, "early-dismissal", "Correction: Wednesday dismissal is 12:00 PM, not 12:30 PM. Please update pickup plans.", A, "The pickup time changed to 12:00 PM, requiring the parent to revise already-made plans."),
        ),
    ),
    BenchmarkCase(
        "menus_and_newsletters",
        "Lunch menu and newsletter updates",
        "Routine informational publications require no response.",
        (
            Event("c05e01", "2026-10-01T08:00:00", SCHOOL, "lunch-menu", "October lunch menu: the attached schedule lists daily meals. No response is needed.", I, "The lunch menu is informational and explicitly requires no response."),
            Event("c05e02", "2026-10-01T08:05:00", SCHOOL, "weekly-newsletter", "This week's newsletter includes classroom photos and a recap. There are no forms or action items.", I, "The newsletter is a recap with no forms or action items."),
            Event("c05e03", "2026-10-01T19:00:00", PARENT, "weekly-newsletter", "Parent read the newsletter and took no action because it contained no action items."),
            Event("c05e04", "2026-10-02T12:00:00", SCHOOL, "lunch-menu", "Menu update: Tuesday's side changes from carrots to peas. No action is required.", I, "The menu correction is informational and does not require parent action."),
        ),
    ),
    BenchmarkCase(
        "field_trip_canceled",
        "Completed field trip later canceled",
        "Cancellation matters even though permission is already complete.",
        (
            Event("c06e01", "2026-10-05T09:00:00", SCHOOL, "farm-trip", "Submit the farm field-trip permission form by October 8.", A, "The parent must submit a field-trip permission form by October 8."),
            Event("c06e02", "2026-10-06T18:00:00", PARENT, "farm-trip", "Parent submitted the form; status is 'complete'."),
            Event("c06e03", "2026-10-07T09:00:00", SCHOOL, "farm-trip", "We received the farm field-trip form. Nothing else is needed.", I, "This only confirms the completed form and explicitly says nothing else is needed."),
            Event("c06e04", "2026-10-09T14:00:00", SCHOOL, "farm-trip", "The October 15 farm field trip is canceled. Students will follow the normal school schedule.", A, "The cancellation changes the child's schedule and any field-trip plans the parent made."),
        ),
    ),
    BenchmarkCase(
        "payment_stale_reminder",
        "Payment completed before stale overdue reminder",
        "A paid balance makes the delayed reminder obsolete.",
        (
            Event("c07e01", "2026-10-12T08:00:00", SCHOOL, "activity-fee", "The $20 art activity fee is due October 16. Please pay through the portal.", A, "The parent must pay the $20 activity fee by October 16."),
            Event("c07e02", "2026-10-13T17:00:00", PARENT, "activity-fee", "Parent paid $20; receipt 4812 shows a zero balance."),
            Event("c07e03", "2026-10-14T08:00:00", SCHOOL, "activity-fee", "Overdue reminder: pay the $20 art fee. Automated from the October 12 unpaid list; payments may take two days to appear.", I, "The receipt and zero balance prove payment is complete, and the message identifies itself as a stale automated reminder."),
        ),
    ),
    BenchmarkCase(
        "required_item_duplicate",
        "Required item provided before duplicate request",
        "Thread state shows that the requested item is already at school.",
        (
            Event("c08e01", "2026-10-19T09:00:00", SCHOOL, "headphones", "Please send labeled headphones with Eli by Thursday for the listening activity.", A, "The parent must provide labeled headphones by Thursday."),
            Event("c08e02", "2026-10-20T08:00:00", PARENT, "headphones", "Parent sent labeled headphones; teacher replied in the portal that they were received."),
            Event("c08e03", "2026-10-21T07:00:00", SCHOOL, "headphones", "Class reminder sent to every family: please send labeled headphones by Thursday.", I, "The teacher already confirmed receipt of Eli's headphones, and this is an untargeted duplicate request with no new requirement."),
        ),
    ),
    BenchmarkCase(
        "event_date_changed",
        "Event date changed after family planned",
        "A schedule change remains important after the original notice was handled.",
        (
            Event("c09e01", "2026-10-26T08:00:00", SCHOOL, "fall-concert", "The fall concert is November 12 at 6:00 PM. Please arrange student arrival by 5:30 PM.", A, "The parent must plan for the student's 5:30 PM arrival on November 12."),
            Event("c09e02", "2026-10-26T20:00:00", PARENT, "fall-concert", "Parent arranged work coverage and transportation for November 12."),
            Event("c09e03", "2026-10-29T13:00:00", SCHOOL, "fall-concert", "Date change: the concert is now November 19 at 6:00 PM; student arrival remains 5:30 PM.", A, "The concert moved to November 19, so the parent must revise arrangements made for the original date."),
        ),
    ),
    BenchmarkCase(
        "interleaved_threads",
        "Interleaved library and math threads",
        "Completion in one thread must not suppress a new obligation in another.",
        (
            Event("c10e01", "2026-11-02T08:00:00", SCHOOL, "library-book", "Please return Noor's library book by Friday.", A, "The parent must ensure the library book is returned by Friday."),
            Event("c10e02", "2026-11-02T09:00:00", SCHOOL, "math-class", "November math newsletter: students are beginning fractions. No action is needed.", I, "The math newsletter is informational and explicitly requires no action."),
            Event("c10e03", "2026-11-03T08:00:00", PARENT, "library-book", "Parent put the book in Noor's backpack; librarian confirmed its return."),
            Event("c10e04", "2026-11-04T10:00:00", SCHOOL, "math-class", "Update: each student must bring a basic calculator for Monday's lesson. Please send one by Monday.", A, "A new math-class requirement asks the parent to provide a calculator by Monday."),
            Event("c10e05", "2026-11-04T11:00:00", SCHOOL, "library-book", "Automated library reminder: return the book by Friday. Today's returns are not yet reflected.", I, "The librarian confirmed the book was returned; this library reminder is stale and does not affect the separate calculator request."),
            Event("c10e06", "2026-11-05T07:30:00", PARENT, "math-class", "Parent packed a calculator in Noor's backpack."),
        ),
    ),
    BenchmarkCase(
        "requirement_reactivated",
        "Completed obligation reactivated by changed requirements",
        "A new signature requirement makes an earlier completion insufficient.",
        (
            Event("c11e01", "2026-11-09T08:00:00", SCHOOL, "health-form", "Complete the annual allergy form by November 13; a parent signature is sufficient.", A, "The parent must complete and sign the annual allergy form by November 13."),
            Event("c11e02", "2026-11-09T18:00:00", PARENT, "health-form", "Parent submitted the signed allergy form."),
            Event("c11e03", "2026-11-10T09:00:00", SCHOOL, "health-form", "Your allergy form was received and marked complete. No action is needed.", I, "The school confirms the requirement is complete and asks for no further action."),
            Event("c11e04", "2026-11-12T10:00:00", SCHOOL, "health-form", "Requirement change: forms listing an epinephrine injector now also need a physician signature. Your form lists one; upload the signed page by November 18.", A, "The rule changed and specifically requires this parent to obtain and upload a physician-signed page by November 18."),
            Event("c11e05", "2026-11-16T16:00:00", PARENT, "health-form", "Parent uploaded the physician-signed page; portal status returned to 'complete'."),
        ),
    ),
    BenchmarkCase(
        "reminder_with_new_action",
        "Reminder containing a new required action",
        "The message's substance, not its reminder label, controls the decision.",
        (
            Event("c12e01", "2026-11-16T08:00:00", SCHOOL, "science-fair", "Science fair reminder: families may visit November 20 at 6:00 PM. Attendance is optional and no RSVP is needed.", I, "The event is optional and the original notice explicitly requires no RSVP."),
            Event("c12e02", "2026-11-16T19:00:00", PARENT, "science-fair", "Parent noted the optional fair on the family calendar."),
            Event("c12e03", "2026-11-18T09:00:00", SCHOOL, "science-fair", "Science fair reminder: because of a new capacity limit, every attending family must RSVP by noon tomorrow. Submit the RSVP form if you plan to attend.", A, "The capacity change creates a new RSVP requirement with a noon-tomorrow deadline for families planning to attend."),
        ),
    ),
)
