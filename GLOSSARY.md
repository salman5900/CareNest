# CareNest

A web platform for independent living support that connects elderly people with trusted local helpers, family members, and administrators.

## Language

### Roles

**Elder**:
An older adult who manages daily care needs, requests assistance, books helpers, tracks medicines and appointments, stores health records, and can trigger an **SOS Alert**.
_Avoid_: Senior, patient, elderly user, client

**Helper**:
A vetted local person who offers everyday services such as grocery shopping, medicine collection, or household help and fulfills **Service Requests** for an **Elder**.
_Avoid_: Caregiver, volunteer, worker, provider

**Family Member**:
An authorized relative or trusted contact linked to one or more **Elders** to monitor activities, view assigned **Helper** visits, and receive notifications including **SOS Alerts**.
_Avoid_: Relative, guardian, watcher

**Admin**:
A platform administrator who verifies **Helpers**, manages users and bookings, and oversees system-wide activity and **SOS Alerts**.
_Avoid_: Moderator, superuser, staff

### Core Concepts

**Service Request**:
A request created by an **Elder** (by form or voice) for everyday assistance such as grocery shopping, medicine collection, or household help.
_Avoid_: Task, job, order, ticket

**Booking**:
An accepted or scheduled assignment linking an **Elder**, a **Service Request**, and a verified **Helper** for a specific visit window.
_Avoid_: Appointment (reserve **Appointment** for hospital/doctor visits), reservation

**Appointment**:
A medical or hospital visit scheduled for an **Elder**.
_Avoid_: Booking

**SOS Alert**:
An urgent emergency signal raised by an **Elder** that captures available location details and immediately notifies linked **Family Members** and **Admins**.
_Avoid_: Emergency ticket, panic ping

**Family Link Code**:
A short unique code owned by an **Elder** that a **Family Member** enters once to establish an authorized monitoring link (revocable by the **Elder** or an **Admin**).
_Avoid_: Invite token, referral code

**Verification Status**:
The review state of a **Helper** account (`PENDING`, `VERIFIED`, or `REJECTED`); only `VERIFIED` **Helpers** can be recommended or booked.
_Avoid_: Approval flag, active status

**Health Record**:
A private medical report, prescription, or health note belonging to an **Elder**, accessible only to that **Elder**, linked **Family Members**, and **Admins**.
_Avoid_: Medical file, upload, document

**Dose Log**:
A timestamped record tracking whether an **Elder**'s scheduled medicine dose was taken or missed.
_Avoid_: Pill history, reminder log

**Notification**:
An in-app update delivered to an **Elder**, **Helper**, **Family Member**, or **Admin** about bookings, missed medicines, appointments, or **SOS Alerts**.
_Avoid_: Message, push alert
