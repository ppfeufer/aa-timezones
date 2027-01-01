"""
Test checks for access to timezones
"""

# Standard Library
from http import HTTPStatus

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Time Zones
from timezones.constants import AA_TIMEZONE_DEFAULT_PANELS
from timezones.models import TimezoneData, Timezones
from timezones.tests.fixtures.randomise import random_id


class TestAccess(NoSocketsTestCase):
    """
    Test module access
    """

    def setUp(self) -> None:
        """
        Set up groups and users

        :return:
        :rtype:
        """

        self.user = AuthUtils.create_member(username="William Riker")
        AuthUtils.add_main_character_2(
            user=self.user,
            name="William Riker",
            character_id=random_id(),
            corp_id=random_id(),
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=random_id(),
            alliance_name="United Federation of Planets",
        )

        self.html_menu = f"""
            <li class="d-flex flex-wrap m-2 p-2 pt-0 pb-0 mt-0 mb-0 me-0 pe-0">
                <i class="nav-link fa-regular fa-clock fa-fw fa-fw align-self-center me-3 active"></i>
                <a class="nav-link flex-fill align-self-center me-auto active" href="{reverse('timezones:index')}">
                    Time Zones
                </a>
            </li>
        """

        self.header_nav_brand = """
            <div class="navbar-brand">Time Zones</div>
        """

    def test_access_to_index_for_logged_in_user(self):
        """
        Test should open the index view for logged-in user

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(path=reverse(viewname="timezones:index"))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertContains(response=response, text=self.html_menu, html=True)
        self.assertContains(response=response, text=self.header_nav_brand, html=True)

    def test_access_to_index_as_public_page(self):
        """
        Test should open the index view as public page

        :return:
        :rtype:
        """

        response = self.client.get(path=reverse(viewname="timezones:index"))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertContains(response=response, text=self.header_nav_brand, html=True)


class TestIndexView(NoSocketsTestCase):
    """
    Test access to the index view
    """

    def setUp(self) -> None:
        """
        Set up a Starfleet user for view tests.

        :return:
        """

        Group.objects.create(name="Starfleet Officers")

        self.user = AuthUtils.create_member(username="William Riker")
        AuthUtils.add_main_character_2(
            user=self.user,
            name="William Riker",
            character_id=random_id(),
            corp_id=random_id(),
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=random_id(),
            alliance_name="United Federation of Planets",
        )

    def test_default_timezones(self):
        """
        Test default timezones

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user)

        res = self.client.get(path=reverse(viewname="timezones:index"))

        self.assertListEqual(
            list1=res.context["timezones"], list2=AA_TIMEZONE_DEFAULT_PANELS
        )

    def test_custom_timezones(self):
        """
        Test custom timezones

        :return:
        :rtype:
        """

        self.client.force_login(user=self.user)

        timezone_info = TimezoneData.objects.create(
            timezone_name="Europe/Berlin",
            utc_offset="+0100",
            panel_id="europe-berlin",
        )
        Timezones.objects.create(
            panel_name="Europe/Berlin",
            is_enabled=True,
            timezone=timezone_info,
        )

        res = self.client.get(path=reverse(viewname="timezones:index"))

        self.assertQuerySetEqual(
            qs=res.context["timezones"],
            values=Timezones.objects.all(),
            transform=lambda x: x,
        )
