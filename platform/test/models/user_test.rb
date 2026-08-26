# frozen_string_literal: true

require "test_helper"

class UserTest < ActiveSupport::TestCase
  test "valid user" do
    user = User.new(
      name: "New User",
      email: "new@example.com",
      password: "password123",
      password_confirmation: "password123"
    )
    assert user.valid?
  end

  test "requires unique email" do
    duplicate = User.new(
      name: "Duplicate",
      email: users(:one).email,
      password: "password123",
      password_confirmation: "password123"
    )
    assert_not duplicate.valid?
    assert_includes duplicate.errors[:email], "has already been taken"
  end

  test "requires valid email format" do
    user = User.new(
      name: "Bad Email",
      email: "not-an-email",
      password: "password123",
      password_confirmation: "password123"
    )
    assert_not user.valid?
  end

  test "requires minimum password length" do
    user = User.new(
      name: "Short Pass",
      email: "short@example.com",
      password: "short",
      password_confirmation: "short"
    )
    assert_not user.valid?
  end

  test "admin role" do
    assert users(:admin).admin?
    assert_not users(:one).admin?
  end
end
