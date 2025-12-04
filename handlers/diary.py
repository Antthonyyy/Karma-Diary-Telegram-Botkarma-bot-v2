"""
FSM хендлеры для записи в дневник
aiogram 3.x style
"""

import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import texts
import keyboards as kb
import database as db
from utils import is_subscription_active

logger = logging.getLogger(__name__)

router = Router(name="diary_fsm")


# ============== СОСТОЯНИЯ ==============

class DiaryStates(StatesGroup):
    """Состояния для записи в дневник"""
    waiting_for_pluses = State()
    waiting_for_minuses = State()
    waiting_for_antidote = State()


# ============== НАЧАЛО ЗАПИСИ ==============

@router.callback_query(F.data == "write_pluses")
async def start_diary_entry(callback: CallbackQuery, state: FSMContext):
    """Начало записи - плюсы"""
    await callback.answer()
    
    user = await db.get_user(callback.from_user.id)
    if not user or not is_subscription_active(user):
        await callback.message.answer(texts.SUBSCRIPTION_REQUIRED)
        return
    
    # Сохраняем принцип в состояние
    await state.update_data(principle_id=user['current_principle'])
    await state.set_state(DiaryStates.waiting_for_pluses)
    
    await callback.message.answer(
        texts.DIARY_PLUSES_PROMPT,
        parse_mode="Markdown",
        reply_markup=kb.get_skip_keyboard("skip_pluses")
    )


# ============== ПЛЮСЫ ==============

@router.message(DiaryStates.waiting_for_pluses)
async def process_pluses(message: Message, state: FSMContext):
    """Обработка плюсов"""
    await state.update_data(pluses=message.text)
    await state.set_state(DiaryStates.waiting_for_minuses)
    
    await message.answer(
        texts.DIARY_MINUSES_PROMPT,
        parse_mode="Markdown",
        reply_markup=kb.get_skip_keyboard("skip_minuses")
    )


@router.callback_query(F.data == "skip_pluses", DiaryStates.waiting_for_pluses)
async def skip_pluses(callback: CallbackQuery, state: FSMContext):
    """Пропуск плюсов"""
    await callback.answer()
    await state.update_data(pluses=None)
    await state.set_state(DiaryStates.waiting_for_minuses)
    
    await callback.message.answer(
        texts.DIARY_MINUSES_PROMPT,
        parse_mode="Markdown",
        reply_markup=kb.get_skip_keyboard("skip_minuses")
    )


# ============== МИНУСЫ ==============

@router.message(DiaryStates.waiting_for_minuses)
async def process_minuses(message: Message, state: FSMContext):
    """Обработка минусов"""
    await state.update_data(minuses=message.text)
    await state.set_state(DiaryStates.waiting_for_antidote)
    
    await message.answer(
        texts.DIARY_ANTIDOTE_PROMPT,
        parse_mode="Markdown",
        reply_markup=kb.get_skip_keyboard("skip_antidote")
    )


@router.callback_query(F.data == "skip_minuses", DiaryStates.waiting_for_minuses)
async def skip_minuses(callback: CallbackQuery, state: FSMContext):
    """Пропуск минусов"""
    await callback.answer()
    await state.update_data(minuses=None)
    await state.set_state(DiaryStates.waiting_for_antidote)
    
    await callback.message.answer(
        texts.DIARY_ANTIDOTE_PROMPT,
        parse_mode="Markdown",
        reply_markup=kb.get_skip_keyboard("skip_antidote")
    )


# ============== АНТИДОТ ==============

@router.message(DiaryStates.waiting_for_antidote)
async def process_antidote(message: Message, state: FSMContext):
    """Обработка антидота и сохранение"""
    data = await state.get_data()
    
    await db.save_diary_entry(
        user_id=message.from_user.id,
        principle_id=data.get('principle_id', 1),
        pluses=data.get('pluses'),
        minuses=data.get('minuses'),
        antidote=message.text
    )
    
    await state.clear()
    
    await message.answer(
        texts.DIARY_SAVED,
        parse_mode="Markdown",
        reply_markup=kb.get_main_menu_keyboard()
    )


@router.callback_query(F.data == "skip_antidote", DiaryStates.waiting_for_antidote)
async def skip_antidote(callback: CallbackQuery, state: FSMContext):
    """Пропуск антидота и сохранение"""
    await callback.answer()
    
    data = await state.get_data()
    
    await db.save_diary_entry(
        user_id=callback.from_user.id,
        principle_id=data.get('principle_id', 1),
        pluses=data.get('pluses'),
        minuses=data.get('minuses'),
        antidote=None
    )
    
    await state.clear()
    
    await callback.message.answer(
        texts.DIARY_SAVED,
        parse_mode="Markdown",
        reply_markup=kb.get_main_menu_keyboard()
    )
