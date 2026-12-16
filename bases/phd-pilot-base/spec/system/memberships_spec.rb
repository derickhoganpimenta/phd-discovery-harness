# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Memberships", type: :system do
  before { sign_in_as(:operator) }

  it "suspends an active membership" do
    membership = memberships(:alice_active)
    visit suspend_membership_path(membership)
    fill_in "Suspension Reason", with: "Payment overdue"
    click_button "Confirm Suspension"

    expect(page).to have_content("Membership was suspended")
    expect(page).to have_content("Suspended")
    expect(page).to have_content("Payment overdue")
  end

  it "reactivates a suspended membership" do
    membership = memberships(:bob_suspended)
    submit_patch reactivate_membership_path(membership)
    visit membership_path(membership)

    expect(page).to have_content("Active")
    expect(page).not_to have_content("Test suspension")
  end

  it "cancels an active membership" do
    membership = memberships(:alice_active)
    visit cancel_membership_path(membership)
    click_button "Confirm Cancellation"

    expect(page).to have_content("Membership was cancelled")
    expect(page).to have_content("Cancelled")
  end
end
