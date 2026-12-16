class Membership < ApplicationRecord
  include MembershipStateMachine

  belongs_to :member
  belongs_to :membership_plan

  enum :status, { active: 0, suspended: 1, cancelled: 2 }

  validates :starts_on, presence: true
  validates :status, presence: true
end
