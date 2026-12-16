# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Member area", type: :system do
  it "shows only the member's own information" do
    sign_in_as(:member_user)
    expect(page).to have_content("My Profile")
    expect(page).to have_content("Alice Johnson")
    expect(page).to have_content("My Enrollments")
    expect(page).not_to have_link("Members")
    expect(page).not_to have_link("Users")
  end

  it "redirects members away from staff areas" do
    sign_in_as(:member_user)
    visit members_path
    expect(page).to have_current_path(profile_path)
    expect(page).to have_content("Please use your member area")
  end
end
