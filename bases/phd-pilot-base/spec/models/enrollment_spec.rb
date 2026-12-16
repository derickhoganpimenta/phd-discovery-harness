# frozen_string_literal: true

require "rails_helper"

RSpec.describe Enrollment do
  describe "validations" do
    it "prevents duplicate active enrollments" do
      enrollment = described_class.new(
        member: members(:alice),
        class_session: class_sessions(:yoga),
        enrolled_at: Time.current,
        status: :active
      )

      expect(enrollment).not_to be_valid
      expect(enrollment.errors[:member]).to include("already has an active enrollment for this class")
    end

    it "prevents enrollment in a cancelled class" do
      enrollment = described_class.new(
        member: members(:alice),
        class_session: class_sessions(:cancelled),
        enrolled_at: Time.current,
        status: :active
      )

      expect(enrollment).not_to be_valid
      expect(enrollment.errors[:class_session]).to include("is cancelled and cannot accept enrollments")
    end

    it "prevents enrollment when at capacity" do
      enrollment = described_class.new(
        member: Member.create!(first_name: "New", last_name: "Member", email: "new@example.com", status: :active),
        class_session: class_sessions(:yoga),
        enrolled_at: Time.current,
        status: :active
      )

      expect(enrollment).not_to be_valid
      expect(enrollment.errors[:class_session]).to include("has reached capacity")
    end

    it "does not count cancelled enrollments toward capacity" do
      enrollments(:bob_yoga).cancel!

      enrollment = described_class.new(
        member: Member.create!(first_name: "Open", last_name: "Spot", email: "open@example.com", status: :active),
        class_session: class_sessions(:yoga),
        enrolled_at: Time.current,
        status: :active
      )

      expect(enrollment).to be_valid
    end
  end
end
