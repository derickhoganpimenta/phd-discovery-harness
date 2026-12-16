# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Members", type: :system do
  before { sign_in_as(:operator) }

  it "lists members" do
    visit members_path
    expect(page).to have_content("Alice Johnson")
    expect(page).to have_content("Bob Smith")
  end

  it "searches members by name" do
    visit members_path
    fill_in "q", with: "Alice"
    click_button "Search"
    expect(page).to have_content("Alice Johnson")
    expect(page).not_to have_content("Bob Smith")
  end

  it "creates a member" do
    visit new_member_path
    fill_in "First name", with: "New"
    fill_in "Last name", with: "Person"
    fill_in "Email", with: "new.person@example.com"
    fill_in "Phone", with: "555-9999"
    select "Active", from: "Status"
    click_button "Create Member"

    expect(page).to have_content("Member was successfully created")
    expect(page).to have_content("New Person")
    expect(page).to have_content("new.person@example.com")
  end

  it "edits a member" do
    member = members(:alice)
    visit edit_member_path(member)
    fill_in "Phone", with: "555-1111"
    click_button "Update Member"

    expect(page).to have_content("Member was successfully updated")
    expect(page).to have_content("555-1111")
  end

  it "shows membership and enrollment sections on member detail" do
    visit member_path(members(:alice))
    expect(page).to have_content("Current Membership")
    expect(page).to have_content("Membership History")
    expect(page).to have_content("Enrollments")
    expect(page).to have_link("Enroll in Class")
  end
end
