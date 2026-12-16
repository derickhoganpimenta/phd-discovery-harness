# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Class sessions", type: :system do
  before { sign_in_as(:operator) }

  it "enrolls a member from the class page" do
    class_session = class_sessions(:pilates)
    visit new_class_session_enrollment_path(class_session)
    select "Bob Smith", from: "Member"
    click_button "Enroll"

    expect(page).to have_content("Member was enrolled successfully")
    expect(page).to have_content("Bob Smith")
  end

  it "enrolls a member from the member page" do
    member = members(:alice)
    visit new_member_enrollment_path(member)
    select "Pilates Fundamentals", from: "Class"
    click_button "Enroll"

    expect(page).to have_content("Member was enrolled successfully")
    expect(page).to have_content("Pilates Fundamentals")
  end

  it "prevents enrollment when class is at capacity" do
    class_session = class_sessions(:yoga)
    extra = Member.create!(first_name: "Extra", last_name: "Member", email: "extra@example.com", status: :active)

    visit new_class_session_enrollment_path(class_session)
    select extra.full_name, from: "Member"
    click_button "Enroll"

    expect(page).to have_content("has reached capacity")
  end

  it "cancels a class and creates notification logs when requested" do
    class_session = class_sessions(:workshop)
    expect {
      visit cancel_class_session_path(class_session)
      fill_in "Cancellation Reason", with: "Instructor unavailable"
      check "Notify enrolled members?"
      click_button "Confirm Cancellation"
      expect(page).to have_content("Class was cancelled")
    }.to change(NotificationLog, :count).by(1)

    expect(page).to have_content("Cancelled")
    expect(page).to have_content("Instructor unavailable")
  end
end
