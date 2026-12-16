# frozen_string_literal: true

SEED_PASSWORD = "password123"

puts "Resetting seed data..."

NotificationLog.delete_all
Enrollment.delete_all
Membership.delete_all
ClassSession.delete_all
Member.update_all(user_id: nil)
Member.delete_all
MembershipPlan.delete_all
User.delete_all

puts "Creating users..."

admin = User.create!(
  name: "Admin User",
  email: "admin@pilot.local",
  password: SEED_PASSWORD,
  role: :admin
)

operator = User.create!(
  name: "Operator User",
  email: "operator@pilot.local",
  password: SEED_PASSWORD,
  role: :operator
)

member_user = User.create!(
  name: "Alice Johnson",
  email: "member1@pilot.local",
  password: SEED_PASSWORD,
  role: :member
)

puts "Creating membership plans..."

basic = MembershipPlan.create!(
  name: "Basic",
  description: "Access to standard classes and basic amenities.",
  monthly_price: 29.99,
  active: true
)

premium = MembershipPlan.create!(
  name: "Premium",
  description: "Priority booking and extended class access.",
  monthly_price: 59.99,
  active: true
)

enterprise = MembershipPlan.create!(
  name: "Enterprise",
  description: "Full access with dedicated support.",
  monthly_price: 99.99,
  active: true
)

puts "Creating members..."

member_data = [
  { first_name: "Alice", last_name: "Johnson", email: "alice.johnson@example.com", phone: "555-0101", status: :active },
  { first_name: "Bob", last_name: "Smith", email: "bob.smith@example.com", phone: "555-0102", status: :active },
  { first_name: "Carol", last_name: "Williams", email: "carol.williams@example.com", phone: "555-0103", status: :active },
  { first_name: "David", last_name: "Brown", email: "david.brown@example.com", phone: "555-0104", status: :active },
  { first_name: "Emma", last_name: "Davis", email: "emma.davis@example.com", phone: "555-0105", status: :active },
  { first_name: "Frank", last_name: "Miller", email: "frank.miller@example.com", phone: "555-0106", status: :active },
  { first_name: "Grace", last_name: "Wilson", email: "grace.wilson@example.com", phone: "555-0107", status: :active },
  { first_name: "Henry", last_name: "Moore", email: "henry.moore@example.com", phone: "555-0108", status: :active },
  { first_name: "Isabella", last_name: "Taylor", email: "isabella.taylor@example.com", phone: "555-0109", status: :active },
  { first_name: "Jack", last_name: "Anderson", email: "jack.anderson@example.com", phone: "555-0110", status: :inactive }
]

members = member_data.map do |attrs|
  Member.create!(attrs)
end

alice = members[0]
alice.update!(user: member_user)

puts "Creating memberships..."

Membership.create!(member: alice, membership_plan: premium, status: :active, starts_on: Date.new(2025, 1, 1))
Membership.create!(member: members[1], membership_plan: basic, status: :active, starts_on: Date.new(2025, 2, 1))
Membership.create!(member: members[2], membership_plan: premium, status: :suspended, starts_on: Date.new(2024, 6, 1),
  suspension_reason: "Temporary financial hardship", suspended_at: Time.zone.local(2025, 3, 15, 10, 0))
Membership.create!(member: members[3], membership_plan: enterprise, status: :cancelled, starts_on: Date.new(2024, 1, 1), ends_on: Date.new(2024, 12, 31))
Membership.create!(member: members[4], membership_plan: basic, status: :active, starts_on: Date.new(2025, 3, 1))
Membership.create!(member: members[5], membership_plan: premium, status: :active, starts_on: Date.new(2025, 4, 1))
Membership.create!(member: members[6], membership_plan: basic, status: :suspended, starts_on: Date.new(2024, 9, 1),
  suspension_reason: "Medical leave", suspended_at: Time.zone.local(2025, 2, 1, 9, 0))
Membership.create!(member: members[7], membership_plan: enterprise, status: :active, starts_on: Date.new(2025, 5, 1))

puts "Creating class sessions..."

base_date = Date.new(2025, 8, 1)

yoga = ClassSession.create!(
  title: "Morning Yoga",
  description: "Gentle yoga session for all levels.",
  starts_at: Time.zone.local(2025, 9, 1, 8, 0),
  ends_at: Time.zone.local(2025, 9, 1, 9, 0),
  capacity: 15,
  status: :scheduled
)

pilates = ClassSession.create!(
  title: "Pilates Fundamentals",
  description: "Core strength and flexibility training.",
  starts_at: Time.zone.local(2025, 9, 2, 10, 0),
  ends_at: Time.zone.local(2025, 9, 2, 11, 0),
  capacity: 12,
  status: :scheduled
)

spin = ClassSession.create!(
  title: "Spin Class",
  description: "High-intensity cycling workout.",
  starts_at: Time.zone.local(2025, 9, 3, 17, 0),
  ends_at: Time.zone.local(2025, 9, 3, 18, 0),
  capacity: 3,
  status: :scheduled
)

hiit = ClassSession.create!(
  title: "HIIT Training",
  description: "High-intensity interval training.",
  starts_at: Time.zone.local(2025, 9, 4, 7, 0),
  ends_at: Time.zone.local(2025, 9, 4, 8, 0),
  capacity: 20,
  status: :scheduled
)

meditation = ClassSession.create!(
  title: "Meditation Workshop",
  description: "Guided meditation and mindfulness.",
  starts_at: Time.zone.local(2025, 8, 15, 18, 0),
  ends_at: Time.zone.local(2025, 8, 15, 19, 0),
  capacity: 10,
  status: :completed
)

cancelled_class = ClassSession.create!(
  title: "Evening Stretch",
  description: "Relaxing stretch session.",
  starts_at: Time.zone.local(2025, 7, 20, 19, 0),
  ends_at: Time.zone.local(2025, 7, 20, 20, 0),
  capacity: 10,
  status: :cancelled,
  cancellation_reason: "Instructor unavailable",
  cancelled_at: Time.zone.local(2025, 7, 18, 14, 0)
)

strength = ClassSession.create!(
  title: "Strength Training",
  description: "Full body strength workout.",
  starts_at: Time.zone.local(2025, 9, 5, 16, 0),
  ends_at: Time.zone.local(2025, 9, 5, 17, 0),
  capacity: 8,
  status: :scheduled
)

boxing = ClassSession.create!(
  title: "Boxing Basics",
  description: "Introductory boxing techniques.",
  starts_at: Time.zone.local(2025, 9, 6, 11, 0),
  ends_at: Time.zone.local(2025, 9, 6, 12, 0),
  capacity: 10,
  status: :scheduled
)

dance = ClassSession.create!(
  title: "Dance Fitness",
  description: "Fun cardio dance workout.",
  starts_at: Time.zone.local(2025, 8, 10, 10, 0),
  ends_at: Time.zone.local(2025, 8, 10, 11, 0),
  capacity: 15,
  status: :completed
)

puts "Creating enrollments..."

enrollment_time = Time.zone.local(2025, 8, 1, 10, 0)

[
  [ alice, yoga ],
  [ members[1], yoga ],
  [ members[2], yoga ],
  [ members[4], pilates ],
  [ members[5], pilates ],
  [ alice, spin ],
  [ members[1], spin ],
  [ members[3], spin ],
  [ members[6], hiit ],
  [ members[7], hiit ],
  [ alice, strength ],
  [ members[1], boxing ],
  [ members[4], boxing ],
  [ members[5], dance ],
  [ alice, meditation ]
].each do |member, class_session|
  Enrollment.create!(member: member, class_session: class_session, status: :active, enrolled_at: enrollment_time)
end

cancelled_enrollment = Enrollment.create!(
  member: members[8],
  class_session: yoga,
  status: :cancelled,
  enrolled_at: Time.zone.local(2025, 7, 25, 9, 0),
  cancelled_at: Time.zone.local(2025, 7, 28, 11, 0)
)

Enrollment.create!(
  member: members[3],
  class_session: cancelled_class,
  status: :cancelled,
  enrolled_at: Time.zone.local(2025, 7, 10, 9, 0),
  cancelled_at: Time.zone.local(2025, 7, 18, 14, 0)
)

puts "Creating notification logs..."

[ alice, members[1], members[3] ].each do |member|
  NotificationLog.create!(
    member: member,
    notification_type: "class_cancellation",
    subject: "Class Cancelled: Evening Stretch",
    body: "The class \"Evening Stretch\" scheduled for July 20, 2025 19:00 has been cancelled. Reason: Instructor unavailable",
    status: :sent,
    metadata: {
      class_session_id: cancelled_class.id,
      cancellation_reason: "Instructor unavailable"
    }
  )
end

puts "Seed complete!"
puts "  Users: #{User.count}"
puts "  Members: #{Member.count}"
puts "  Membership Plans: #{MembershipPlan.count}"
puts "  Memberships: #{Membership.count}"
puts "  Class Sessions: #{ClassSession.count}"
puts "  Enrollments: #{Enrollment.count}"
puts "  Notification Logs: #{NotificationLog.count}"
