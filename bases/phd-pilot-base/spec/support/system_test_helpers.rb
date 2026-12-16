# frozen_string_literal: true

module SystemTestHelpers
  PASSWORD = "password123"

  def sign_in_as(user_fixture)
    user = users(user_fixture)
    visit new_session_path
    fill_in "Email", with: user.email
    fill_in "Password", with: PASSWORD
    click_button "Sign In"
  end

  def submit_patch(path)
    page.driver.submit :patch, path, {}
  end
end

RSpec.configure do |config|
  config.include SystemTestHelpers, type: :system
end
