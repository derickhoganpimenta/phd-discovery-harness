# frozen_string_literal: true

require "rails_helper"

RSpec.describe ClassCancellationService do
  describe ".call" do
    it "creates notification logs when notify_members is enabled" do
      class_session = class_sessions(:yoga)

      expect {
        described_class.call(
          class_session: class_session,
          cancellation_reason: "Facility maintenance",
          notify_members: true
        )
      }.to change(NotificationLog, :count).by(2)

      expect(class_session.reload).to be_cancelled
      NotificationLog.find_each do |log|
        expect(log.notification_type).to eq("class_cancellation")
        expect(log).to be_sent
      end
    end

    it "does not create notification logs when notify_members is false" do
      class_session = ClassSession.create!(
        title: "Test Class",
        description: "Test",
        starts_at: 1.day.from_now,
        ends_at: 1.day.from_now + 1.hour,
        capacity: 10,
        status: :scheduled
      )

      expect {
        described_class.call(
          class_session: class_session,
          cancellation_reason: "No notification needed",
          notify_members: false
        )
      }.not_to change(NotificationLog, :count)
    end
  end
end
