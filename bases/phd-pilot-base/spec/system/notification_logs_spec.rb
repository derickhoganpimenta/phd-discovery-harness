# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Notification logs", type: :system do
  before { sign_in_as(:admin) }

  it "lists notification logs for admins" do
    NotificationLog.create!(
      member: members(:alice),
      notification_type: "class_cancellation",
      subject: "Test Notification",
      body: "A class was cancelled.",
      status: :sent,
      metadata: {}
    )

    visit notification_logs_path
    expect(page).to have_content("Notification Logs")
    expect(page).to have_content("Test Notification")
    expect(page).to have_content("Alice Johnson")
  end
end
