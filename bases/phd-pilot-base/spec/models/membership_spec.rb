# frozen_string_literal: true

require "rails_helper"

RSpec.describe Membership do
  describe "#suspend!" do
    it "suspends an active membership with a reason" do
      membership = memberships(:alice_active)
      membership.suspend!(reason: "Payment overdue")

      expect(membership).to be_suspended
      expect(membership.suspension_reason).to eq("Payment overdue")
      expect(membership.suspended_at).not_to be_nil
    end

    it "requires a reason" do
      membership = memberships(:alice_active)

      expect { membership.suspend!(reason: "") }.to raise_error(ArgumentError)
    end

    it "cannot suspend a non-active membership" do
      membership = memberships(:bob_suspended)

      expect { membership.suspend!(reason: "Again") }.to raise_error(ActiveRecord::RecordInvalid)
    end
  end

  describe "#reactivate!" do
    it "reactivates a suspended membership" do
      membership = memberships(:bob_suspended)
      membership.reactivate!

      expect(membership).to be_active
      expect(membership.suspension_reason).to be_nil
      expect(membership.suspended_at).to be_nil
    end

    it "cannot reactivate an active membership" do
      membership = memberships(:alice_active)

      expect { membership.reactivate! }.to raise_error(ActiveRecord::RecordInvalid)
    end

    it "cannot reactivate a cancelled membership" do
      membership = memberships(:bob_cancelled)

      expect { membership.reactivate! }.to raise_error(ActiveRecord::RecordInvalid)
    end
  end

  describe "#cancel!" do
    it "cancels an active membership" do
      membership = memberships(:alice_active)
      membership.cancel!

      expect(membership).to be_cancelled
    end

    it "cancels a suspended membership" do
      membership = memberships(:bob_suspended)
      membership.cancel!

      expect(membership).to be_cancelled
    end

    it "cannot suspend a cancelled membership" do
      membership = memberships(:bob_cancelled)

      expect { membership.suspend!(reason: "Nope") }.to raise_error(ActiveRecord::RecordInvalid)
    end
  end
end
