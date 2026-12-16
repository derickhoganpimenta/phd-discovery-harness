# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Sessions", type: :system do
  it "redirects unauthenticated users to sign in" do
    visit root_path
    expect(page).to have_current_path(new_session_path)
  end

  it "signs in an admin and shows the dashboard" do
    sign_in_as(:admin)
    expect(page).to have_current_path(root_path)
    expect(page).to have_content("Dashboard")
    expect(page).to have_content("Members")
  end

  it "signs in a member and shows their profile" do
    sign_in_as(:member_user)
    expect(page).to have_current_path(profile_path)
    expect(page).to have_content("My Profile")
    expect(page).to have_content("Alice Johnson")
  end

  it "signs out" do
    sign_in_as(:admin)
    click_button "Sign out"
    expect(page).to have_current_path(new_session_path)
    expect(page).to have_content("Signed out successfully")
  end

  it "shows an error for invalid credentials" do
    visit new_session_path
    fill_in "Email", with: "wrong@example.com"
    fill_in "Password", with: "wrong"
    click_button "Sign In"
    expect(page).to have_content("Invalid email or password")
  end
end
