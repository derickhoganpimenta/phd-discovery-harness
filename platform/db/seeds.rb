# frozen_string_literal: true

admin = User.find_or_initialize_by(email: "admin@harness.local")
admin.assign_attributes(name: "Harness Admin", password: "password123", role: :admin)
admin.save!

demo = User.find_or_initialize_by(email: "researcher@harness.local")
demo.assign_attributes(name: "Demo Researcher", password: "password123", role: :user)
demo.save!

puts "Seeded users: admin@harness.local / researcher@harness.local (password123)"
